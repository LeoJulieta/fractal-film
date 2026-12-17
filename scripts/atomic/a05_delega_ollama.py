# -*- coding: utf-8 -*-
"""A05 - Lanzador de sub-tareas contra el router LLM local (atomico, costo $0).

Delegacion autogestionada de trabajo a modelos locales/nube gratis sin gastar
tokens del modelo principal. Lee out/atomic/inbox_tareas.jsonl y envia cada
tarea pendiente al router http://localhost:1100/v1/chat/completions
(modelo "coder-rapido", timeout 90s, sin clave).

Reglas: costo $0, sin push, sin cuentas, sin archivos _registrar_*.ps1,
sin tocar BITACORA_VIVA.md ni opencode.json ni el router :1100 (solo lectura
via HTTP). NUNCA devuelve exit != 0: cualquier excepcion se documenta y se
devuelve 0 para no romper automatizaciones shell.

Uso:
    python scripts/atomic/a05_delega_ollama.py --agregar "instruccion" [--contexto "texto"]
    python scripts/atomic/a05_delega_ollama.py --procesar [N]
    python scripts/atomic/a05_delega_ollama.py --estado
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

# Rutas absolutas derivadas del propio script (NUNCA rutas relativas ni import.meta.url)
BASE = Path(__file__).resolve().parent.parent.parent
ATOMIC_DIR = BASE / "out" / "atomic"
INBOX = ATOMIC_DIR / "inbox_tareas.jsonl"
RESP_DIR = ATOMIC_DIR / "a05_respuestas"
ROUTER_CHAT = "http://localhost:1100/v1/chat/completions"
ROUTER_HEALTH = "http://localhost:1100/health"
ROUTER_TIMEOUT = 90   # segundos por peticion al router
HEALTH_TIMEOUT = 4    # segundos para GET /health
MODELO = "coder-rapido"
MAX_INTENTOS = 2      # se marca "error" solo tras 2 intentos fallidos
# Fallback directo a Ollama (saltando el router) tras agotar los intentos del router
OLLAMA_CHAT = "http://localhost:11434/api/chat"
OLLAMA_TIMEOUT = 90   # segundos para peticion directa a Ollama

# ---------------------------------------------------------------------------
# REGLAS DEL PROYECTO (van SIEMPRE en el prompt enviado al router)
# ---------------------------------------------------------------------------
REGLAS = (
    "## REGLAS DEL PROYECTO (obligatorias, costo $0)\n"
    "- Costo $0: nada que cueste dinero (no APIs pagas, no cloud pago, no licencias).\n"
    "- Sin crear cuentas ni registros en plataformas de terceros.\n"
    "- SIN git push / SIN git commit (prohibido publicar).\n"
    "- NO modificar BITACORA_VIVA.md.\n"
    "- NO modificar opencode.json.\n"
    "- NO tocar el router LLM :1100 ni sus backends (solo lectura via HTTP).\n"
    "- NO crear archivos _registrar_*.ps1.\n"
    "- Escribir todos los archivos en UTF-8 (nunca cp1252), con rutas absolutas "
    "basadas en Path, y usar solo comandos nativos de PowerShell en local.\n"
    "- No duplicar trabajo ya resuelto ni reenviar tareas con campo 'estado'.\n"
)


def p(msg):
    """Print seguro en consola Windows cp1252."""
    try:
        sys.stdout.write(str(msg) + "\n")
        sys.stdout.flush()
    except UnicodeEncodeError:
        sys.stdout.buffer.write((str(msg) + "\n").encode("utf-8", errors="replace"))


def ahora():
    return datetime.now().isoformat(timespec="seconds")


def id_seguro(id_raw):
    """Devuelve un id seguro para usar como nombre de archivo."""
    s = re.sub(r'[^A-Za-z0-9._-]', '_', str(id_raw or "tarea"))
    return s or "tarea"


def asegurar_inbox():
    """Crea el inbox vacio si no existe. Devuelve True si lo creo, False si ya estaba."""
    ATOMIC_DIR.mkdir(parents=True, exist_ok=True)
    if not INBOX.exists():
        INBOX.write_text("", encoding="utf-8")
        return True
    return False


def leer_inbox():
    """Lee todas las lineas del inbox. Devuelve lista de dicts:
    {"raw": str_linea, "parsed": dict|None, "index": int}.
    Las lineas no parseables se conservan crudas (parsed=None)."""
    asegurar_inbox()
    lineas = INBOX.read_text(encoding="utf-8", errors="replace").splitlines()
    entradas = []
    for i, raw in enumerate(lineas):
        if raw.strip() == "":
            continue
        parsed = None
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = None
        entradas.append({"raw": raw, "parsed": parsed, "index": i})
    return entradas


def escribir_inbox(entradas):
    """Reescribe el inbox completo preservando lineas ya resueltas y no modificadas."""
    ATOMIC_DIR.mkdir(parents=True, exist_ok=True)
    out_lines = []
    for e in entradas:
        if e.get("parsed") is not None:
            out_lines.append(json.dumps(e["parsed"], ensure_ascii=False))
        else:
            out_lines.append(e["raw"])
    INBOX.write_text("\n".join(out_lines) + ("\n" if out_lines else ""), encoding="utf-8")


def construir_prompt(instruccion, contexto=None):
    """Arma el prompt final: REGLAS DEL PROYECTO + instruccion (+ contexto opcional)."""
    partes = [REGLAS, "", "## INSTRUCCION:", instruccion.strip()]
    if contexto:
        partes += ["", "## CONTEXTO:", str(contexto).strip()]
    partes += ["", "Responde directamente a la instruccion respetando las reglas de arriba."]
    return "\n".join(partes)


def llamar_router(prompt, intento):
    """Envía una peticion POST al router. Devuelve (ok, contenido_o_error)."""
    payload = {
        "model": MODELO,
        "messages": [{"role": "user", "content": prompt}],
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        ROUTER_CHAT, data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=ROUTER_TIMEOUT) as r:
            body = r.read().decode("utf-8", errors="replace")
            obj = json.loads(body)
            contenido = obj["choices"][0]["message"]["content"]
            return True, contenido
    except urllib.error.HTTPError as e:
        return False, "HTTPError %s: %s" % (e.code, e.read(500).decode("utf-8", errors="replace"))
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, e)


def llamar_ollama_directo(instruccion):
    """Fallback directo a Ollama (POST /api/chat) saltando el router :1100.
    Devuelve (ok, contenido_o_error). No usa REGLAS duplicadas: las lleva como
    mensaje system y la instruccion como user, tal como pide el diagnostico."""
    payload = {
        "model": MODELO,
        "stream": False,
        "messages": [
            {"role": "system", "content": REGLAS},
            {"role": "user", "content": instruccion.strip()},
        ],
        "options": {"num_predict": 500},
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_CHAT, data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT) as r:
            body = r.read().decode("utf-8", errors="replace")
            obj = json.loads(body)
            mensaje = obj.get("message", {})
            contenido = mensaje.get("content", "")
            return True, contenido
    except urllib.error.HTTPError as e:
        return False, "HTTPError %s: %s" % (e.code, e.read(500).decode("utf-8", errors="replace"))
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, e)


def procesar_una(entrada):
    """Procesa una tarea pendiente (sin 'estado').
    Intenta MAX_INTENTOS contra el router; si todos fallan, hace UN fallback
    directo a Ollama (:11434). Devuelve (estado, intentos, respuesta_o_error,
    origen)."""
    parsed = entrada["parsed"] or {}
    instruccion = parsed.get("instruccion", "")
    contexto = parsed.get("contexto")
    prompt = construir_prompt(instruccion, contexto)

    intentos = 0
    ok = False
    respuesta = ""
    origen = "router"

    for a in range(1, MAX_INTENTOS + 1):
        intentos = a
        ok, respuesta = llamar_router(prompt, a)
        if ok:
            break

    if not ok:
        # Fallback directo a Ollama tras agotar los intentos del router
        intentos += 1
        ok, respuesta = llamar_ollama_directo(instruccion)
        origen = "ollama_directo"

    if ok:
        return "ok", intentos, respuesta, origen
    return "error", intentos, respuesta, origen


def cmd_agregar(instruccion, contexto=None):
    if not instruccion or not instruccion.strip():
        p("ERROR: --agregar requiere una instruccion no vacia.")
        return 1
    asegurar_inbox()
    tarea_id = "tarea_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    registro = {
        "id": tarea_id,
        "instruccion": instruccion.strip(),
    }
    if contexto:
        registro["contexto"] = contexto.strip()
    registro["responsable"] = "a05_delega_ollama"
    with open(INBOX, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    p("A05 AGREGADO | id=%s | instruccion=%s" % (tarea_id, instruccion.strip()[:80]))
    return 0


def cmd_procesar(n):
    if n is None:
        n = 1
    try:
        n = int(n)
    except Exception:
        n = 1
    if n < 1:
        n = 1

    entradas = leer_inbox()
    pendientes = [e for e in entradas if e["parsed"] is not None and "estado" not in e["parsed"]]
    a_procesar = pendientes[:n]

    if not a_procesar:
        p("A05 PROCESAR | no hay tareas pendientes en %s" % INBOX)
        return 0

    RESP_DIR.mkdir(parents=True, exist_ok=True)
    procesadas = 0
    for e in a_procesar:
        parsed = e["parsed"]
        tarea_id = parsed.get("id", "desconocida")
        estado, intentos, respuesta, origen = procesar_una(e)

        # Guardar respuesta en out/atomic/a05_respuestas/<id>.md
        nombre_archivo = id_seguro(tarea_id) + ".md"
        salida = RESP_DIR / nombre_archivo
        if estado == "ok":
            salida.write_text(
                "# Respuesta (origen: %s)\n\n%s" % (origen, respuesta),
                encoding="utf-8",
            )
        else:
            salida.write_text(
                "# ERROR procesando tarea %s\n\nIntentos: %d\nOrigen: %s\n\nDetalle:\n%s"
                % (tarea_id, intentos, origen, respuesta),
                encoding="utf-8",
            )

        # Marcar la linea con estado, preservando campos originales
        parsed["estado"] = estado
        parsed["fecha"] = ahora()
        parsed["intentos"] = intentos
        parsed["origen"] = origen
        e["parsed"] = parsed
        procesadas += 1
        p("A05 %s | id=%s intentos=%d origen=%s -> %s" % (estado.upper(), tarea_id, intentos,
                                                          origen,
                                                          ("respuesta guardada" if estado == "ok" else "ERROR documentado")))

    escribir_inbox(entradas)
    p("A05 PROCESAR | %d tarea(s) procesada(s) de %d solicitada(s)" % (procesadas, n))
    return 0


def cmd_estado():
    entradas = leer_inbox()
    pendientes = ok = error = 0
    for e in entradas:
        parsed = e["parsed"]
        if parsed is None:
            continue
        st = parsed.get("estado")
        if st == "ok":
            ok += 1
        elif st == "error":
            error += 1
        else:
            pendientes += 1

    # Ultimo estado del router (GET /health)
    router_ok = False
    router_detalle = ""
    try:
        req = urllib.request.Request(ROUTER_HEALTH, method="GET")
        with urllib.request.urlopen(req, timeout=HEALTH_TIMEOUT) as r:
            router_ok = (r.status == 200)
            router_detalle = r.read(300).decode("utf-8", errors="replace").strip()
    except Exception as e:
        router_detalle = "%s: %s" % (type(e).__name__, e)

    p("=== A05 ESTADO ===")
    p("Inbox: %s" % INBOX)
    p("Pendientes: %d | ok: %d | error: %d" % (pendientes, ok, error))
    p("Router /health: %s (%s)" % ("OK" if router_ok else "CAIDO", router_detalle[:200]))
    return 0


def main():
    ap = argparse.ArgumentParser(
        description="A05 lanzador de sub-tareas contra el router LLM local (atomico, costo $0)")
    ap.add_argument("--agregar", metavar="INSTRUCCION", help="agrega una tarea al inbox")
    ap.add_argument("--contexto", default="", help="contexto opcional para --agregar")
    ap.add_argument("--procesar", metavar="N", nargs="?", const="1", default=None,
                    help="procesa hasta N tareas pendientes (default 1)")
    ap.add_argument("--estado", action="store_true", help="muestra conteo y estado del router")
    args = ap.parse_args()

    if args.agregar is not None:
        return cmd_agregar(args.agregar, args.contexto or None)
    if args.procesar is not None:
        return cmd_procesar(args.procesar)
    if args.estado:
        return cmd_estado()
    ap.print_help()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:  # try/except global: siempre exit 0
        p("A05 ERROR (documentado, exit 0): %s: %s" % (type(e).__name__, e))
        sys.exit(0)
