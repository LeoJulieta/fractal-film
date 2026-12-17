"""
PIPELINE MAESTRO - De dolor a oferta lista para vender (punta a punta)
========================================================================
Une TODO el sistema:
  1. Lee dolores (de investigacion o los que le pases)
  2. Sugiere tipo de producto
  3. Genera el producto digital
  4. Genera la oferta completa (copy + landing + listado + precios)
  5. Registra todo en bitacora y logs

Uso:
    python scripts/pipeline_maestro.py --listar
    python scripts/pipeline_maestro.py --dolor "no tengo tiempo para editar videos"
    python scripts/pipeline_maestro.py --archivo out/dolores.json
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
LOGS = ROOT / "logs"
OUT.mkdir(exist_ok=True)
LOGS.mkdir(exist_ok=True)


def safe_print(text: str):
    """Imprime sin fallar por encoding de consola Windows (cp1252)."""
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "cp1252"
        print(text.encode(enc, errors="replace").decode(enc))


def run_script(nombre, args, timeout=60):
    cmd = [sys.executable, str(ROOT / "scripts" / nombre)] + args
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           timeout=timeout, cwd=str(ROOT))
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "timeout"


def procesar_dolor(dolor: str, nombre: str = ""):
    """Procesa UN dolor: genera producto + oferta."""
    nombre = nombre or dolor[:30].replace(" ", "-")
    resultado = {"dolor": dolor, "fecha": datetime.now(timezone.utc).isoformat()}

    print(f"\n{'='*60}")
    print(f"[DOLOR] {dolor}")
    print(f"{'='*60}")

    # Paso 1: Generar producto digital
    print("\n[1/2] Generando producto digital...")
    code, out, err = run_script("pipeline_productos.py",
                                ["--dolor", dolor, "--nombre", nombre])
    resultado["producto"] = {"ok": code == 0, "salida": out[-500:]}
    safe_print(out if code == 0 else f"  ERROR: {err[-200:]}")

    # Paso 2: Generar oferta completa
    print("\n[2/2] Generando oferta completa...")
    code, out, err = run_script("generador_ofertas.py",
                                ["--dolor", dolor])
    resultado["oferta"] = {"ok": code == 0, "salida": out[-500:]}
    safe_print(out if code == 0 else f"  ERROR: {err[-200:]}")

    resultado["exito"] = resultado["producto"]["ok"] and resultado["oferta"]["ok"]
    return resultado


def main():
    ap = argparse.ArgumentParser(description="Pipeline maestro: dolor -> producto + oferta")
    ap.add_argument("--dolor", action="append", help="Dolor (puedes repetir)")
    ap.add_argument("--archivo", type=str, help="JSON con lista de dolores")
    ap.add_argument("--listar", action="store_true", help="Ver catalogo de productos")
    a = ap.parse_args()

    if a.listar:
        run_script("catalogo_productos.py", ["--listar"])
        return

    dolores = []
    if a.dolor:
        dolores.extend(a.dolor)
    if a.archivo:
        f = Path(a.archivo)
        if f.exists():
            data = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(data, list):
                dolores.extend(data if isinstance(data[0], str)
                               else [d.get("dolor", str(d)) for d in data])
            elif isinstance(data, dict):
                dolores.extend(data.get("dolores", []))

    if not dolores:
        print("Usa --dolor, --archivo o --listar")
        return

    print(f"\n{'#'*60}")
    print(f"# PIPELINE MAESTRO - {len(dolores)} dolor(es)")
    print(f"# {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print(f"{'#'*60}")

    resultados = []
    for i, d in enumerate(dolores, 1):
        print(f"\n--- Procesando {i}/{len(dolores)} ---")
        resultados.append(procesar_dolor(d))

    # Resumen
    exitosos = sum(1 for r in resultados if r.get("exito"))
    print(f"\n{'#'*60}")
    print(f"# RESUMEN: {exitosos}/{len(resultados)} procesados OK")
    print(f"{'#'*60}")

    # Guardar log
    log_file = LOGS / "pipeline_maestro.jsonl"
    with open(log_file, "a", encoding="utf-8") as f:
        for r in resultados:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Bitacora
    bitacora = ROOT / "BITACORA_VIVA.md"
    if bitacora.exists():
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M")
        with open(bitacora, "a", encoding="utf-8") as f:
            f.write(f"- [{ahora}] [avance] PIPELINE MAESTRO ejecutado: "
                    f"{exitosos}/{len(resultados)} dolores procesados "
                    f"(producto+oferta generados). Log: logs/pipeline_maestro.jsonl\n")
        print("  Bitacora actualizada.")


if __name__ == "__main__":
    main()
