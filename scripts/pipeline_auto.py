"""
PIPELINE AUTO - Ciclo completo de punta a punta en UN SOLO COMANDO
=================================================================
1. Escanea arbitraje real (APIs publicas sin credenciales)
2. Revisa programador de tareas (limite 20 min)
3. Actualiza reporte de ganancias
4. Escribe resumen del dia
5. Si hay IA disponible via router :1100, genera analisis con IA

Sin intervencion del usuario. Ejecutar:
    python scripts/pipeline_auto.py
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGS = ROOT / "logs"
OUT = ROOT / "out"
LOGS.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)


def safe_print(text: str):
    """Imprime sin fallar por encoding de consola Windows (cp1252)."""
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "cp1252"
        print(text.encode(enc, errors="replace").decode(enc))


def run(script, args=None, timeout=120):
    cmd = [sys.executable, str(ROOT / "scripts" / script)] + (args or [])
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           timeout=timeout, cwd=str(ROOT))
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "timeout"


def ia_analisis(resumen: str) -> str:
    """Consulta al router LLM :1100 si esta disponible."""
    try:
        import urllib.request
        payload = json.dumps({
            "model": "coder-rapido",
            "messages": [{"role": "user",
                          "content": f"En 3 lineas, analiza y recomienda: {resumen}"}],
            "max_tokens": 400, "stream": False,
        }).encode("utf-8")
        req = urllib.request.Request(
            "http://localhost:1100/v1/chat/completions", data=payload,
            headers={"Content-Type": "application/json",
                     "Authorization": "Bearer auto"})
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        msg = data["choices"][0]["message"]
        return msg.get("content") or msg.get("reasoning") or "(respuesta vacia)"
    except Exception as e:
        return f"(IA no disponible: {e})"


def main():
    ahora = datetime.now(timezone.utc)
    print(f"\n{'#'*64}")
    print(f"# PIPELINE AUTO - {ahora.strftime('%Y-%m-%d %H:%M UTC')}")
    print(f"{'#'*64}")

    resumen = {"fecha": ahora.isoformat(), "pasos": {}}

    # PASO 1: Escaneo de arbitraje real
    print("\n[1/5] Escaneando arbitraje real (Binance/Coinbase/Kraken)...")
    code, out, err = run("arb_scanner_live.py", ["--todos"], timeout=90)
    resumen["pasos"]["arb"] = {"ok": code == 0, "salida": out[-2000:]}
    safe_print(out if code == 0 else f"  ERROR: {err[-300:]}")

    # PASO 2: Estado del programador de tareas
    print("\n[2/5] Revisando programador de tareas (limite 20 min)...")
    code, out, err = run("task_scheduler.py", ["--siguiente"], timeout=30)
    resumen["pasos"]["scheduler"] = {"ok": code == 0, "salida": out[-800:]}
    safe_print(out if code == 0 else f"  ERROR: {err[-300:]}")

    # PASO 3: Reporte de ganancias
    print("\n[3/5] Actualizando reporte de ganancias...")
    code, out, err = run("profit_tracker.py", ["--report"], timeout=30)
    resumen["pasos"]["profit"] = {"ok": code == 0, "salida": out[-1200:]}
    safe_print(out if code == 0 else f"  ERROR: {err[-300:]}")

    # PASO 4: Analisis con IA via router (opcional)
    print("\n[4/5] Consultando IA via router :1100...")
    resumen_ia = resumen["pasos"].get("arb", {}).get("salida", "")[-600:]
    analisis = ia_analisis(resumen_ia)
    resumen["pasos"]["ia"] = {"analisis": analisis}
    safe_print(f"  IA: {analisis[:500]}")

    # PASO 5: Guardar resumen del dia
    print("\n[5/5] Guardando resumen del dia...")
    archivo = OUT / f"pipeline_auto_{ahora.strftime('%Y%m%d_%H%M')}.json"
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(resumen, f, indent=2, ensure_ascii=False)
    print(f"  Guardado: {archivo}")

    # Entrada en bitacora
    bitacora = ROOT / "BITACORA_VIVA.md"
    if bitacora.exists():
        with open(bitacora, "a", encoding="utf-8") as f:
            f.write(f"- [{ahora.strftime('%Y-%m-%d %H:%M')}] [verificacion] "
                    f"PIPELINE AUTO ejecutado sin intervencion: arb="
                    f"{'OK' if resumen['pasos']['arb']['ok'] else 'FAIL'}, "
                    f"scheduler={'OK' if resumen['pasos']['scheduler']['ok'] else 'FAIL'}, "
                    f"profit={'OK' if resumen['pasos']['profit']['ok'] else 'FAIL'}, "
                    f"IA={'respondio' if 'no disponible' not in analisis else 'no disponible'}.\n")
        print("  Bitacora actualizada.")

    print(f"\n{'#'*64}")
    print("# PIPELINE AUTO COMPLETADO")
    print(f"{'#'*64}")


if __name__ == "__main__":
    main()