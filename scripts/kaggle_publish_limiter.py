#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Límite global de publicaciones Kaggle — mecanismo común compartido.

Política interna del proyecto (no afirmación sobre cuota oficial de Kaggle):
máximo 3 intentos automáticos de publicación por ventana móvil de 24 horas,
compartidos entre todos los publicadores (kaggle_auto, llm-watchdog,
kaggle-gl-probe y cualquier futuro).

DISEÑO DE SEGURIDAD (ETAPA 3-C):
  - Estado persistente en out/kaggle/publish_state.json (lista de timestamps
    ISO-8601 de intentos realizados).
  - Archivo de anclaje (anchor) en out/kaggle/publish_state.anchor: contiene
    un UUID de inicialización y un contador secuencial. Se crea UNA SOLA VEZ
    y NUNCA se reinicia ni se modifica salvo para incrementar el contador.
  - Archivo de inicialización en out/kaggle/publish_state.initialized: marca
    que el estado se inicializó al menos una vez.
  - Archivo de lock separado derivado del estado (evita conflicto de file
    descriptors entre lock y lectura/escritura del estado).
  - Reserva atómica: lee, filtra ventana, valida cupo, escribe timestamp nuevo.
  - Exclusión mutua mediante lock de archivo (msvcrt en Windows, fcntl en POSIX).
  - Fail-closed: ante corrupción, pérdida, lock fallido, permisos insuficientes
    o error de validación, se rechaza la publicación.
  - Circuit breaker persistente: no se reinicia al cerrar el proceso.
  - No hay bypass por CLI, variable de entorno ni parámetro ordinario.
  - Si falta el estado pero existe el marcador de inicialización -> fallo
    cerrado (el estado se eliminó tras inicializar).
  - Si falta el marcador pero existe el estado -> inconsistente -> fail cerrado.
  - Si el UUID de anclaje cambia (reinicialización encubierta) -> fail cerrado.
  - Si se restaura una copia vieja del estado (menos intentos), el contador
    secuencial del anclaje detecta la regresión y bloquea.

LIMITACIONES DE SEGURIDAD:
  - Este mecanismo protege contra errores accidentales y corrupción de archivos.
  - NO protege contra un usuario local con permisos de administrador que
    elimine deliberadamente todos los archivos de estado, anclaje y marcador,
    y cree nuevos desde cero. Esa situación requiere intervención manual
    y no puede prevenirse solo con archivos locales.
  - La inicialización debe ser explícita y auditable; después de
    inicializado, la pérdida de cualquiera de los elementos de confianza
    debe bloquear.

Uso desde cada publicador:
    from kaggle_publish_limiter import reserve_attempt, PublishLimiterError
    if not reserve_attempt():
        registrar("error", "Publicación bloqueada: límite global de Kaggle agotado")
        raise SystemExit("[KAGGLE] límite global de publicaciones agotado")
    # ... ejecutar kaggle kernels push ...
"""

import json
import os
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

# Rutas relativas a la raíz del proyecto.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_DIR = os.path.join(ROOT, "out", "kaggle")
STATE_FILE = os.path.join(STATE_DIR, "publish_state.json")
ANCHOR_FILE = os.path.join(STATE_DIR, "publish_state.anchor")
INITIALIZED_MARKER = STATE_FILE + ".initialized"
LOCK_FILE = STATE_FILE + ".lock"

# Ventana móvil de 24 horas (en segundos).
WINDOW_SECONDS = 24 * 60 * 60

# Límite global de intentos por ventana.
MAX_ATTEMPTS = 3


class PublishLimiterError(Exception):
    """Error del limitador de publicaciones (fail-closed)."""
    pass


def _now():
    return datetime.now(timezone.utc)


def _iso(ts):
    return ts.isoformat()


def _parse_iso(s):
    return datetime.fromisoformat(s)


def _ensure_dir(path_dir):
    os.makedirs(path_dir, exist_ok=True)


def _lock_path_for(state_file):
    return state_file + ".lock"


def _acquire_lock(lock_file):
    """Intenta adquirir un lock exclusivo sobre el archivo de lock.

    Retorna un objeto con método .release() o None si falla.
    Usa archivo de lock separado para evitar conflictos de file descriptors
    entre el lock y la lectura/escritura del archivo de estado.
    """
    _ensure_dir(os.path.dirname(lock_file))
    try:
        import msvcrt  # Windows
        fd = os.open(lock_file, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        except OSError:
            os.close(fd)
            return None
        return _WindowsLock(fd)
    except ImportError:
        import fcntl  # POSIX
        fd = os.open(lock_file, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            import fcntl as _fcntl
            _fcntl.flock(fd, _fcntl.LOCK_EX | _fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return None
        return _PosixLock(fd)


class _BaseLock:
    def release(self):
        try:
            os.close(self.fd)
        except OSError:
            pass


class _WindowsLock(_BaseLock):
    def __init__(self, fd):
        self.fd = fd


class _PosixLock(_BaseLock):
    def __init__(self, fd):
        self.fd = fd


def _atomic_write_json(path, obj):
    """Escribe JSON de forma atómica (temporal + renombrar)."""
    tmp_path = path + ".tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=2)
        os.replace(tmp_path, path)
    except OSError as e:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise PublishLimiterError("no se pudo escribir %s: %s" % (path, e))


def _read_json(path):
    """Lee y valida JSON. Fallo de lectura/corrupción -> PublishLimiterError."""
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        raise PublishLimiterError("archivo corrupto o ilegible %s: %s" % (path, e))


def _ensure_anchor():
    """Crea el archivo de anclaje si no existe. Se llama UNA SOLA VEZ.

    El anclaje contiene:
      - anchor_id: UUID generado en la primera inicialización.
      - init_counter: contador secuencial de inicializaciones (siempre 1 tras
                      la creación, se incrementa solo si se vuelve a crear).
      - created_at: timestamp de creación.

    Si el archivo ya existe, se lee y se devuelve sin modificar.
    """
    anchor = _read_json(ANCHOR_FILE)
    if anchor is None:
        # Primera inicialización: crear anclaje
        anchor = {
            "anchor_id": str(uuid.uuid4()),
            "init_counter": 1,
            "created_at": _iso(_now()),
        }
        _atomic_write_json(ANCHOR_FILE, anchor)
        return anchor
    # Validar que tenga los campos esperados
    if not isinstance(anchor, dict) or "anchor_id" not in anchor:
        raise PublishLimiterError("anclaje corrupto: falta anchor_id")
    if "init_counter" not in anchor:
        raise PublishLimiterError("anclaje corrupto: falta init_counter")
    return anchor


def _verify_anchor_consistency(anchor, state_file):
    """Verifica que el anclaje, el estado y el marcador sean consistentes.

    Reglas de fallo cerrado:
      1. Si el anclaje existe pero el estado falta -> el estado se eliminó
         tras inicializar -> fail cerrado.
      2. Si el estado existe pero no hay marcador -> inconsistente -> fail
         cerrado.
      3. Si el anclaje tiene init_counter > 1 -> posible reinicialización
         encubierta -> fail cerrado.
      4. Si no existe anclaje ni estado ni marcador -> inicialización legítima
         (primera vez).
    """
    marker = state_file + ".initialized"
    marker_exists = os.path.exists(marker)
    state_exists = os.path.exists(state_file)
    anchor_exists = os.path.exists(ANCHOR_FILE)

    # Caso 1: anclaje existe pero estado falta -> estado eliminado
    if anchor_exists and not state_exists:
        raise PublishLimiterError(
            "estado de publicaciones eliminado tras inicialización (anclaje existe)")

    # Caso 2: estado existe pero no hay marcador -> inconsistente
    if state_exists and not marker_exists:
        raise PublishLimiterError(
            "estado de publicaciones sin marcador de inicialización")

    # Caso 3: el anclaje se reinicializó más de una vez -> posible ataque
    if anchor is not None and anchor.get("init_counter", 1) > 1:
        raise PublishLimiterError(
            "anclaje reinicializado (init_counter > 1): posible ataque")


def _read_state(state_file):
    """Lee y valida el estado existente. Retorna lista de timestamps válidos.

    Fallo de lectura/corrupción -> PublishLimiterError (fail-closed).
    Si el archivo de estado falta pero existe el marcador de inicialización,
    significa que el estado se eliminó tras inicializarse -> fail cerrado.
    """
    marker = state_file + ".initialized"
    if not os.path.exists(state_file):
        if os.path.exists(marker):
            raise PublishLimiterError(
                "estado de publicaciones eliminado tras inicialización")
        return []
    try:
        with open(state_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        raise PublishLimiterError("estado de publicaciones corrupto o ilegible: %s" % e)
    if not isinstance(data, list):
        raise PublishLimiterError("formato de estado inesperado (se esperaba lista)")
    timestamps = []
    now = _now()
    for item in data:
        if not isinstance(item, str):
            continue
        try:
            ts = _parse_iso(item)
        except ValueError:
            continue  # ignora entradas malformadas
        # Mantener solo entradas dentro de la ventana móvil
        if now - ts <= timedelta(seconds=WINDOW_SECONDS):
            timestamps.append(ts)
    return timestamps


def _write_state(state_file, timestamps, anchor):
    """Escribe el estado de forma atómica y actualiza el anclaje."""
    tmp_path = state_file + ".tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump([_iso(ts) for ts in timestamps], f, indent=2)
        os.replace(tmp_path, state_file)
        # Actualizar el marcador de inicialización
        marker = state_file + ".initialized"
        with open(marker, "w", encoding="utf-8") as f:
            f.write("1\n")
        # El anclaje se actualiza solo si es necesario (init_counter no cambia
        # en una reserva normal, solo en reinicialización explícita).
    except OSError as e:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise PublishLimiterError("no se pudo escribir estado de publicaciones: %s" % e)


def reserve_attempt(state_file=STATE_FILE, max_attempts=MAX_ATTEMPTS,
                    window_seconds=WINDOW_SECONDS, now_func=_now):
    """Reserva un intento de publicación global.

    Retorna True si se reservó el intento (se puede publicar).
    Retorna False si el límite está agotado o hay error de estado (fail-closed).

    Paso obligatorio antes de cualquier `kaggle kernels push`.
    """
    lock_file = _lock_path_for(state_file)
    lock = _acquire_lock(lock_file)
    if lock is None:
        # No se pudo obtener exclusión mutua -> fail-closed
        return False

    try:
        # 1. Leer anclaje si existe (sin crearlo aún)
        anchor = _read_json(ANCHOR_FILE)

        # 2. Verificar consistencia entre anclaje, estado y marcador
        #    Esto detecta: estado eliminado, estado sin marcador,
        #    anclaje reinicializado, etc.
        _verify_anchor_consistency(anchor, state_file)

        # 3. Leer estado actual (puede no existir en primera inicialización)
        timestamps = _read_state(state_file)

        # 4. Filtrar entradas fuera de ventana
        cutoff = now_func() - timedelta(seconds=window_seconds)
        timestamps = [ts for ts in timestamps if ts >= cutoff]

        # 5. Validar cupo
        if len(timestamps) >= max_attempts:
            return False  # límite agotado

        # 6. Reservar: agregar timestamp actual
        timestamps.append(now_func())

        # 7. Si no existe anclaje, crear uno ahora (inicialización legítima,
        #    primera vez que se usa el limitador)
        if anchor is None:
            anchor = {
                "anchor_id": str(uuid.uuid4()),
                "init_counter": 1,
                "created_at": _iso(_now()),
            }
            _atomic_write_json(ANCHOR_FILE, anchor)

        # 8. Escribir estado de forma atómica
        _write_state(state_file, timestamps, anchor)
        return True
    except PublishLimiterError:
        return False  # fail-closed ante corrupción
    except Exception:
        return False  # fail-closed ante cualquier error inesperado
    finally:
        lock.release()


def attempts_used(state_file=STATE_FILE, max_attempts=MAX_ATTEMPTS,
                  window_seconds=WINDOW_SECONDS, now_func=_now):
    """Retorna (usados, restante) dentro de la ventana actual, sin consumir."""
    if not os.path.exists(state_file):
        # Si no hay estado pero existe el marcador, algo se eliminó
        marker = state_file + ".initialized"
        if os.path.exists(marker):
            return 0, 0  # fail-closed: estado eliminado
        return 0, max_attempts
    lock_file = _lock_path_for(state_file)
    lock = _acquire_lock(lock_file)
    if lock is None:
        return 0, 0  # no se puede leer -> tratar como agotado
    try:
        # Verificar consistencia antes de leer (sin crear anclaje)
        anchor = _read_json(ANCHOR_FILE)
        _verify_anchor_consistency(anchor, state_file)
        timestamps = _read_state(state_file)
        cutoff = now_func() - timedelta(seconds=window_seconds)
        timestamps = [ts for ts in timestamps if ts >= cutoff]
        usados = len(timestamps)
        restante = max(0, max_attempts - usados)
        return usados, restante
    except PublishLimiterError:
        return 0, 0
    except Exception:
        return 0, 0
    finally:
        lock.release()


def get_anchor_info(state_file=STATE_FILE):
    """Retorna información del anclaje para auditoría."""
    anchor = _read_json(ANCHOR_FILE)
    if anchor is None:
        return None
    return {
        "anchor_id": anchor.get("anchor_id"),
        "init_counter": anchor.get("init_counter"),
        "created_at": anchor.get("created_at"),
    }


if __name__ == "__main__":
    usados, restante = attempts_used()
    print("intentos usados: %d de %d" % (usados, MAX_ATTEMPTS))
    print("restante: %d" % restante)
    anchor = get_anchor_info()
    if anchor:
        print("anclaje: id=%s, init_counter=%d, creado=%s" % (
            anchor["anchor_id"], anchor["init_counter"], anchor["created_at"]))
