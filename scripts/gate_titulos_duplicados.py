#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
E70.4 — Gate preventivo de títulos duplicados para el canal YouTube.

Por qué: la auditoría del 2026-12-22 encontró 3 Shorts con el mismo título
"The Secret History Behind Christmas" (señal de spam para YouTube). Este gate
impide de forma preventiva publicar títulos duplicados o excesivamente
parecidos, y deja evidencia (coincidencias) para aprobación humana.

Solo librería estándar de Python. Sin red. Sin pagos. Costo USD 0.

Uso:
  python scripts/gate_titulos_duplicados.py --revisar "TÍTULO"
  python scripts/gate_titulos_duplicados.py --registrar --titulo "TÍTULO" [--video-id ID]
  python scripts/gate_titulos_duplicados.py --listar
  python scripts/gate_titulos_duplicados.py --test
  python scripts/gate_titulos_duplicados.py --demo
  [--base-dir DIR]   opcional; por defecto la raíz del proyecto fractal-film

Códigos de salida de --revisar:
  0 = OK publicar (limpio, o WARN: parecido legítimo con diferencia
      semántica clave; queda registrado pero se permite publicar)
  1 = DUPLICADO detectado -> BLOQUEAR y pedir aprobación humana
  2 = error (registro corrupto, argumento inválido, fallo de IO)

Datos:
  out/gate_titulos/registry.jsonl      títulos registrados (histórico)
  out/gate_titulos/coincidencias.jsonl toda coincidencia detectada

Etapa: PROBADO (pruebas individuales satisfactorias).
NO INTEGRADO al flujo real de publicación del agente privado (requiere
aprobación y NO se hizo; ver out/E70_4_gate_titulos.md).
"""

import argparse
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

VERSION = "1.0.0"
UMBRAL_SIMILAR = 0.85  # ratio SequenceMatcher a partir del cual es "similar"

# Stopwords mínimas (es/en): una palabra extra solo cuenta como "diferencia
# semántica clave" si NO es stopword y tiene >= 3 caracteres.
STOPWORDS = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "y", "o", "u",
    "en", "de", "del", "al", "a", "por", "para", "con", "sin", "que", "es",
    "son", "su", "sus", "le", "les", "se", "the", "of", "and", "for", "with",
    "in", "on", "at", "to", "is", "it", "x",
}

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent  # fractal-film/


class RegistryCorrupto(Exception):
    """El registro JSONL no se puede leer con seguridad (fail-closed)."""


# ---------------------------------------------------------------- utilidades

def safe_print(*args):
    """Print a prueba de consolas cp1252 (lección de BITACORA: UnicodeEncodeError)."""
    texto = " ".join(str(a) for a in args)
    try:
        print(texto)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "ascii"
        print(texto.encode(enc, errors="replace").decode(enc, errors="replace"))


def ahora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def normalizar(titulo: str) -> str:
    """Normalización para comparación: minúsculas, sin espacios extra, NFKD sin acentos."""
    t = unicodedata.normalize("NFKD", titulo)
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.lower()
    t = re.sub(r"\s+", " ", t).strip()
    return t


def sha256_titulo(titulo_norm: str) -> str:
    return hashlib.sha256(titulo_norm.encode("utf-8")).hexdigest()


def numeros(titulo_norm: str) -> set:
    """Conjuntos de números (datos) del título, p.ej. {'5'} vs {'10'}."""
    return set(re.findall(r"\d+(?:[.,]\d+)?", titulo_norm))


def palabras_significativas(texto: str) -> list:
    """Palabras alfabéticas de >= 3 letras que no sean stopwords."""
    return [p for p in re.findall(r"[a-zñ]+", texto)
            if len(p) >= 3 and p not in STOPWORDS]


def diferencia_contencion(a: str, b: str):
    """Si uno contiene al otro y lo extra aporta contenido significativo.

    Devuelve (bool, descripcion_del_extra). Cubre variantes legítimas como
    '5 datos del ajo' vs '5 datos del ajo en Argentina'.
    """
    if not a or not b:
        return False, ""
    if a == b:
        return False, ""
    if len(a) <= len(b):
        corto, largo = a, b
    else:
        corto, largo = b, a
    if corto in largo:
        # extra = parte que no está en el corto (primera aparición)
        idx = largo.find(corto)
        extra = (largo[:idx] + " " + largo[idx + len(corto):]).strip()
        if palabras_significativas(extra):
            return True, extra
    return False, ""


# ------------------------------------------------------------- registro/IO

def rutas(base_dir: Path):
    d = Path(base_dir) / "out" / "gate_titulos"
    return d, d / "registry.jsonl", d / "coincidencias.jsonl"


def cargar_registry(ruta: Path) -> list:
    """Lee el registry JSONL. Fail-closed: cualquier línea inválida -> exit 2."""
    entradas = []
    if not ruta.exists():
        return entradas
    with ruta.open("r", encoding="utf-8") as f:
        for i, linea in enumerate(f, 1):
            linea = linea.strip()
            if not linea:
                continue
            try:
                obj = json.loads(linea)
            except json.JSONDecodeError:
                raise RegistryCorrupto(
                    "registry.jsonl corrupto en línea %d: %.80s" % (i, linea))
            if not isinstance(obj, dict) or "titulo" not in obj or "sha256" not in obj:
                raise RegistryCorrupto(
                    "registry.jsonl línea %d: faltan campos obligatorios (titulo/sha256)" % i)
            entradas.append(obj)
    return entradas


def agregar_linea(ruta: Path, obj: dict):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


# ------------------------------------------------------------ lógica del gate

def clasificar(nuevo_norm: str, entradas: list) -> list:
    """Compara el título nuevo contra cada entrada registrada.

    Devuelve lista de hallazgos: (entrada, ratio, tipo, severidad, motivo).
    Severidad: BLOQUEADO (exit 1) o ADVERTENCIA (WARN, exit 0).
    """
    hallazgos = []
    sha_nuevo = sha256_titulo(nuevo_norm)
    for e in entradas:
        ex_norm = normalizar(e.get("titulo", ""))
        if not ex_norm:
            continue
        ratio = difflib.SequenceMatcher(None, nuevo_norm, ex_norm,
                                        autojunk=False).ratio()
        exacto = (nuevo_norm == ex_norm) or (sha_nuevo == e.get("sha256"))
        if exacto:
            hallazgos.append((e, 1.0, "EXACTO", "BLOQUEADO",
                              "título normalizado idéntico"))
            continue
        num_diff = numeros(nuevo_norm) != numeros(ex_norm)
        cont_diff, extra = diferencia_contencion(nuevo_norm, ex_norm)
        if ratio >= UMBRAL_SIMILAR:
            if num_diff or cont_diff:
                partes = []
                if num_diff:
                    partes.append("números/distintos: %s vs %s"
                                  % (sorted(numeros(nuevo_norm)),
                                     sorted(numeros(ex_norm))))
                if cont_diff:
                    partes.append("contenido extra significativo: '%s'" % extra)
                hallazgos.append((e, ratio, "SIMILAR", "ADVERTENCIA",
                                  "; ".join(partes)))
            else:
                hallazgos.append((e, ratio, "SIMILAR", "BLOQUEADO",
                                  "ratio %.2f >= %.2f sin diferencia semántica clave"
                                  % (ratio, UMBRAL_SIMILAR)))
        elif cont_diff:
            # variante legítima por contención (p.ej. sufijo con lugar/dato nuevo)
            hallazgos.append((e, ratio, "CONTENCION", "ADVERTENCIA",
                              "contenido extra significativo: '%s'" % extra))
    return hallazgos


def cmd_revisar(titulo: str, base_dir: Path) -> int:
    if not titulo or not titulo.strip():
        safe_print("[ERROR] --revisar requiere un título no vacío.")
        return 2
    _, reg, coinc = rutas(base_dir)
    try:
        entradas = cargar_registry(reg)
    except RegistryCorrupto as ex:
        safe_print("[ERROR] %s" % ex)
        safe_print("[ERROR] Fail-closed: no se puede revisar contra un registro corrupto.")
        return 2

    nuevo_norm = normalizar(titulo)
    hallazgos = clasificar(nuevo_norm, entradas)

    if not hallazgos:
        safe_print("[OK] Título limpio. Se puede publicar "
                   "(revisado contra %d títulos registrados)." % len(entradas))
        return 0

    peor = None
    for h in hallazgos:
        tipo, severidad, ratio, motivo, e = h[2], h[3], h[1], h[4], h[0]
        agregar_linea(coinc, {
            "fecha": ahora_iso(),
            "tipo": tipo,
            "severidad": severidad,
            "ratio": round(ratio, 4),
            "motivo": motivo,
            "titulo_nuevo": titulo,
            "titulo_existente": e.get("titulo"),
            "fecha_existente": e.get("fecha"),
            "video_id_existente": e.get("video_id"),
            "sha256_existente": e.get("sha256"),
            "accion": ("BLOQUEAR_Y_PEDIR_APROBACION_HUMANA"
                       if severidad == "BLOQUEADO" else "PERMITIDO_CON_WARN"),
        })
        if peor is None or (peor == "ADVERTENCIA" and severidad == "BLOQUEADO"):
            peor = severidad

    n_bloq = sum(1 for h in hallazgos if h[3] == "BLOQUEADO")
    n_warn = sum(1 for h in hallazgos if h[3] == "ADVERTENCIA")

    if n_bloq:
        h = next(h for h in hallazgos if h[3] == "BLOQUEADO")
        e = h[0]
        safe_print("[BLOQUEADO] DUPLICADO detectado (tipo %s, ratio %.2f) contra: '%s' "
                   "(fecha %s, video_id %s)." % (h[2], h[1], e.get("titulo"),
                                                 e.get("fecha"), e.get("video_id")))
        safe_print("[BLOQUEADO] Motivo: %s" % h[4])
        if n_bloq + n_warn > 1:
            safe_print("[BLOQUEADO] (%d coincidencia(s) en total: %d bloqueantes, %d WARN)"
                       % (n_bloq + n_warn, n_bloq, n_warn))
        safe_print("[BLOQUEADO] NO publicar. Pedir aprobación humana antes de continuar.")
        safe_print("[INFO] Coincidencia registrada en %s" % coinc)
        return 1

    # solo WARN
    h = hallazgos[0]
    safe_print("[WARN] Título parecido con diferencia semántica clave: %s" % h[4])
    safe_print("[WARN] Se PERMITE publicar (exit 0) pero queda registrado. "
               "Coincidencia vs '%s' (ratio %.2f)." % (h[0].get("titulo"), h[1]))
    safe_print("[INFO] Registrado en %s" % coinc)
    return 0


def cmd_registrar(titulo: str, video_id, base_dir: Path) -> int:
    if not titulo or not titulo.strip():
        safe_print("[ERROR] --registrar requiere --titulo no vacío.")
        return 2
    _, reg, _ = rutas(base_dir)
    try:
        entradas = cargar_registry(reg)
    except RegistryCorrupto as ex:
        safe_print("[ERROR] %s" % ex)
        return 2

    nuevo_norm = normalizar(titulo)
    sha = sha256_titulo(nuevo_norm)
    entrada = {
        "titulo": titulo.strip(),
        "titulo_normalizado": nuevo_norm,
        "fecha": ahora_iso(),
        "sha256": sha,
        "video_id": video_id,
    }
    try:
        agregar_linea(reg, entrada)
    except OSError as ex:
        safe_print("[ERROR] No se pudo escribir el registry: %s" % ex)
        return 2

    dup = [e for e in entradas
           if normalizar(e.get("titulo", "")) == nuevo_norm or e.get("sha256") == sha]
    safe_print("[OK] Título registrado. sha256(normalizado)=%s" % sha)
    if video_id:
        safe_print("[OK] video_id=%s" % video_id)
    if dup:
        safe_print("[AVISO] Ya existía un título idéntico registrado (%d); "
                   "se agregó igualmente al histórico." % len(dup))
    return 0


def cmd_listar(base_dir: Path) -> int:
    _, reg, _ = rutas(base_dir)
    try:
        entradas = cargar_registry(reg)
    except RegistryCorrupto as ex:
        safe_print("[ERROR] %s" % ex)
        return 2
    if not entradas:
        safe_print("[INFO] Registry vacío (%s no existe o no tiene entradas)." % reg)
        return 0
    safe_print("[INFO] %d título(s) registrado(s):" % len(entradas))
    for i, e in enumerate(entradas, 1):
        vid = e.get("video_id") or "-"
        safe_print("  %2d. %s | %s | video_id=%s | sha256=%.16s..."
                   % (i, e.get("fecha"), e.get("titulo"), vid, e.get("sha256")))
    return 0


# ------------------------------------------------------------------ tests

def _ejecutar_cli(args, base):
    cmd = [sys.executable, str(Path(__file__).resolve()),
           "--base-dir", str(base)] + args
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _nuevo_base():
    return Path(tempfile.mkdtemp(prefix="gate_titulos_test_"))


def _tests():
    resultados = []  # (nombre, ok, detalle)

    def registrar(nombre, fn):
        base = _nuevo_base()
        try:
            ok, detalle = fn(base)
        except Exception as ex:  # noqa: BLE001 - el test nunca debe reventar la suite
            ok, detalle = False, "excepción: %s" % ex
        finally:
            shutil.rmtree(base, ignore_errors=True)
        resultados.append((nombre, ok, detalle))

    def t_exacto_duplicado(base):
        rc1, _ = _ejecutar_cli(["--registrar", "--titulo",
                                "The Secret History Behind Christmas",
                                "--video-id", "TESTVID01"], base)
        rc2, out2 = _ejecutar_cli(["--revisar",
                                   "The Secret History Behind Christmas"], base)
        coinc = base / "out" / "gate_titulos" / "coincidencias.jsonl"
        hay_log = coinc.exists() and "EXACTO" in coinc.read_text(encoding="utf-8")
        ok = rc1 == 0 and rc2 == 1 and hay_log
        return ok, "registrar rc=%d, revisar duplicado rc=%d (esperado 1), log EXACTO=%s" % (
            rc1, rc2, hay_log)

    def t_similar_distinto_warn(base):
        _ejecutar_cli(["--registrar", "--titulo", "5 datos del ajo"], base)
        rc, out = _ejecutar_cli(["--revisar",
                                 "5 datos del ajo en Argentina"], base)
        coinc = base / "out" / "gate_titulos" / "coincidencias.jsonl"
        hay_warn = coinc.exists() and "ADVERTENCIA" in coinc.read_text(encoding="utf-8")
        ok = rc == 0 and hay_warn
        return ok, "revisar variante rc=%d (esperado 0=WARN), log WARN=%s" % (rc, hay_warn)

    def t_limpio(base):
        _ejecutar_cli(["--registrar", "--titulo", "5 datos del ajo"], base)
        rc, _ = _ejecutar_cli(["--revisar",
                               "Cómo reparar una moto en 10 pasos"], base)
        coinc = base / "out" / "gate_titulos" / "coincidencias.jsonl"
        sin_log = not coinc.exists()
        ok = rc == 0 and sin_log
        return ok, "revisar limpio rc=%d (esperado 0), sin coincidencias=%s" % (rc, sin_log)

    def t_registrar_listar(base):
        rc1, _ = _ejecutar_cli(["--registrar", "--titulo", "Datos del ajo",
                                "--video-id", "VID123"], base)
        rc2, out2 = _ejecutar_cli(["--listar"], base)
        reg = base / "out" / "gate_titulos" / "registry.jsonl"
        linea = json.loads(reg.read_text(encoding="utf-8").strip().splitlines()[0])
        sha_ok = linea["sha256"] == sha256_titulo(normalizar("Datos del ajo"))
        contenido = ("Datos del ajo" in out2) and ("VID123" in out2)
        ok = rc1 == 0 and rc2 == 0 and sha_ok and contenido
        return ok, "registrar rc=%d, listar rc=%d, sha256_ok=%s, contenido_ok=%s" % (
            rc1, rc2, sha_ok, contenido)

    def t_corrupto(base):
        gt = base / "out" / "gate_titulos"
        gt.mkdir(parents=True, exist_ok=True)
        (gt / "registry.jsonl").write_text("esto no es json {{{\n", encoding="utf-8")
        rc1, _ = _ejecutar_cli(["--revisar", "cualquier titulo"], base)
        rc2, _ = _ejecutar_cli(["--listar"], base)
        ok = rc1 == 2 and rc2 == 2
        return ok, "registry corrupto: revisar rc=%d, listar rc=%d (esperado 2/2)" % (rc1, rc2)

    def t_numeros_distintos_warn(base):
        _ejecutar_cli(["--registrar", "--titulo", "5 datos del ajo"], base)
        rc, _ = _ejecutar_cli(["--revisar", "10 datos del ajo"], base)
        ok = rc == 0
        return ok, "'5 datos' vs '10 datos' rc=%d (esperado 0=WARN por dato distinto)" % rc

    def t_similar_sin_diferencia_bloquea(base):
        _ejecutar_cli(["--registrar", "--titulo",
                       "The Secret History Behind Christmas"], base)
        rc, _ = _ejecutar_cli(["--revisar",
                               "The Secret History Behind Christmases"], base)
        ok = rc == 1
        return ok, "typo/casi idéntico rc=%d (esperado 1=BLOQUEADO)" % rc

    registrar("positivo_exacto_duplicado_exit1", t_exacto_duplicado)
    registrar("similar_distinto_WARN_exit0", t_similar_distinto_warn)
    registrar("negativo_limpio_exit0", t_limpio)
    registrar("registrar_y_listar", t_registrar_listar)
    registrar("archivo_corrupto_exit2", t_corrupto)
    registrar("numeros_distintos_WARN_exit0", t_numeros_distintos_warn)
    registrar("similar_sin_diferencia_exit1", t_similar_sin_diferencia_bloquea)
    return resultados


def cmd_test() -> int:
    safe_print("=== E70.4 gate_titulos_duplicados --test (v%s) ===" % VERSION)
    resultados = _tests()
    npass = 0
    for nombre, ok, detalle in resultados:
        estado = "PASS" if ok else "FAIL"
        npass += 1 if ok else 0
        safe_print("[%s] %-38s %s" % (estado, nombre, detalle))
    total = len(resultados)
    safe_print("RESULTADO: %d/%d PASS" % (npass, total))
    return 0 if npass == total else 1


# ------------------------------------------------------------------ demo

def cmd_demo() -> int:
    """Demostración en sandbox temporal (NO toca el registry real)."""
    safe_print("=== E70.4 gate_titulos_duplicados --demo (sandbox temporal) ===")
    base = _nuevo_base()
    esperado = 0
    try:
        pasos = [
            (["--registrar", "--titulo", "The Secret History Behind Christmas",
              "--video-id", "DEMO01"], 0, "registrar título original"),
            (["--revisar", "The Secret History Behind Christmas"], 1,
             "revisar duplicado EXACTO -> esperado BLOQUEADO exit 1"),
            (["--registrar", "--titulo", "5 datos del ajo"], 0,
             "registrar segundo título"),
            (["--revisar", "5 datos del ajo en Argentina"], 0,
             "revisar variante legítima -> esperado WARN exit 0"),
            (["--revisar", "La historia secreta de la navidad"], 0,
             "revisar título limpio -> esperado exit 0"),
        ]
        for i, (args, rc_esperado, desc) in enumerate(pasos, 1):
            rc, out = _ejecutar_cli(args, base)
            marca = "OK " if rc == rc_esperado else "MAL"
            if rc != rc_esperado:
                esperado += 1
            safe_print("  [%s] paso %d (%s): rc=%d esperado=%d"
                       % (marca, i, desc, rc, rc_esperado))
        safe_print("--- contenido de registry.jsonl (demo) ---")
        reg = base / "out" / "gate_titulos" / "registry.jsonl"
        if reg.exists():
            for linea in reg.read_text(encoding="utf-8").splitlines():
                if linea.strip():
                    safe_print("  " + linea[:160])
    finally:
        shutil.rmtree(base, ignore_errors=True)
    if esperado:
        safe_print("DEMO FALLIDA: %d paso(s) con comportamiento inesperado." % esperado)
        return 1
    safe_print("DEMO OK: comportamiento verificado en sandbox temporal. "
               "El registry real NO fue tocado.")
    return 0


# ------------------------------------------------------------------- CLI

def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="E70.4 — Gate preventivo de títulos duplicados (canal YouTube). "
                    "Costo USD 0, solo stdlib.")
    grupo = p.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--revisar", metavar="TITULO",
                       help="revisa un título: 0=OK, 1=DUPLICADO (bloquear), 2=error")
    grupo.add_argument("--registrar", action="store_true",
                       help="registra un título publicado (requiere --titulo)")
    grupo.add_argument("--listar", action="store_true",
                       help="lista el registry de títulos")
    grupo.add_argument("--test", action="store_true",
                       help="ejecuta las pruebas internas")
    grupo.add_argument("--demo", action="store_true",
                       help="demostración en sandbox temporal")
    p.add_argument("--titulo", help="título para --registrar")
    p.add_argument("--video-id", help="video_id opcional para --registrar")
    p.add_argument("--base-dir", default=str(RAIZ_PROYECTO),
                       help="raíz del proyecto (donde vive out/); por defecto fractal-film")
    p.add_argument("--version", action="version", version=VERSION)
    args = p.parse_args(argv)

    base = Path(args.base_dir)

    if args.test:
        return cmd_test()
    if args.demo:
        return cmd_demo()
    if args.listar:
        return cmd_listar(base)
    if args.registrar:
        return cmd_registrar(args.titulo or "", args.video_id, base)
    if args.revisar is not None:
        return cmd_revisar(args.revisar, base)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(2)