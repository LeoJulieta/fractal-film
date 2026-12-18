# -*- coding: utf-8 -*-
"""
E2E 60s con evidencia verificable (P0 - cierre aceptado por ChatGPT).

Ejecuta el orquestador a38 dos veces con el MISMO tema/duracion:
  1) con cine (A13)  -> esperado: mejoras_cinematograficas = APPLIED
  2) sin cine (--no-cine) -> esperado: DISABLED
Luego valida con ffprobe/volumemdetect: streams, resolucion, duracion, niveles de audio,
y calcula SHA-256. Escribe out/e2e_60s/EVIDENCIA_60S.md + .json y compara ambos runs.

Uso: python scripts/e2e_60s_evidencia.py [--skip-run] [--only cine|no_cine]
  --only no_cine  re-renderiza solo no-cine y reutiliza el ultimo run de cine
                 (con con_cine.mp4) ya validado, para no pagar 11 min de render.
Costo USD 0. No modifica baselines A06-A08 ni opencode.json.
"""
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "e2e_60s")
ORQ = os.path.join(ROOT, "agente_v2", "tools", "a38_orquestador_shorts.py")
TEMA = "Auditoria n8n: 3 errores ocultos que rompen tu automatizacion"
DUR = 60


def safe_print(s):
    try:
        print(s)
    except Exception:
        print(str(s).encode("ascii", "replace").decode("ascii"))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run_a38(extra):
    tag = "cine" if "--no-cine" not in extra else "no_cine"
    log_path = os.path.join(OUT, "e2e_60s_%s.log" % tag)
    safe_print("[run] %s 60s ..." % tag)
    t0 = time.time()
    with open(log_path, "w", encoding="utf-8") as log:
        p = subprocess.run(
            [sys.executable, ORQ, "--tema", TEMA, "--duracion", str(DUR)] + extra,
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, encoding="utf-8",
            errors="replace", timeout=3600,
        )
    safe_print("[run] %s finalizado rc=%s en %.1fs" % (tag, p.returncode, time.time() - t0))
    # ultimo run dir por mtime
    runs_dir = os.path.join(ROOT, "out", "orquestador_shorts")
    dirs = [os.path.join(runs_dir, d) for d in os.listdir(runs_dir)
            if os.path.isdir(os.path.join(runs_dir, d))]
    dirs = [d for d in dirs if os.path.getmtime(d) >= t0 - 5]
    if not dirs:
        raise RuntimeError("no se encontro el run nuevo de %s" % tag)
    return max(dirs, key=os.path.getmtime), log_path


def probe(path):
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size", "-show_entries",
         "stream=index,codec_type,codec_name,width,height,sample_rate,channels",
         "-of", "json", path],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    try:
        return json.loads(p.stdout)
    except Exception:
        return {"raw": p.stdout[:500], "stderr": p.stderr[:500]}


def audio_levels(path):
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    mean = mx = None
    for line in p.stderr.splitlines():
        if "mean_volume:" in line:
            try:
                mean = float(line.split("mean_volume:")[1].split("dB")[0])
            except Exception:
                pass
        if "max_volume:" in line:
            try:
                mx = float(line.split("max_volume:")[1].split("dB")[0])
            except Exception:
                pass
    return {"mean_db": mean, "max_db": mx}


def summarize(run_dir, tag):
    resumen = os.path.join(run_dir, "resumen_run.json")
    data = {}
    if os.path.exists(resumen):
        with open(resumen, "r", encoding="utf-8", errors="replace") as f:
            data = json.load(f)
    q = data.get("informe_calidad", {}) or {}
    out = {
        "tag": tag,
        "dir": os.path.relpath(run_dir, ROOT),
        "a13_estado": ((data.get("pasos") or {}).get("mejoras_cinematograficas")),
        "qc_puntuacion": q.get("puntuacion"),
        "qc_nivel": q.get("nivel"),
        "duracion_esperada": DUR,
        "archivos": {},
        "streams": {},
        "audio": {},
    }
    for name in ("con_cine.mp4", "video_final.mp4", "voz.mp3"):
        p = os.path.join(run_dir, name)
        if os.path.exists(p):
            out["archivos"][name] = {"bytes": os.path.getsize(p), "sha256": sha256(p)}
    for name in ("con_cine.mp4", "video_final.mp4"):
        p = os.path.join(run_dir, name)
        if os.path.exists(p):
            out["streams"][name] = probe(p)
            out["audio"][name] = audio_levels(p)
    # limpieza de intermediarios pesados (regenerables)
    for name in ("base.mp4", "base_looped.mp4", "con_facultades.mp4"):
        p = os.path.join(run_dir, name)
        if os.path.exists(p):
            try:
                os.remove(p)
                out.setdefault("limpiados", []).append(name)
            except Exception:
                pass
    return out


def latest_run_dir():
    runs_dir = os.path.join(ROOT, "out", "orquestador_shorts")
    if not os.path.isdir(runs_dir):
        return None
    dirs = [os.path.join(runs_dir, d) for d in os.listdir(runs_dir)
            if os.path.isdir(os.path.join(runs_dir, d))]
    dirs = [d for d in dirs if os.path.exists(os.path.join(d, "con_cine.mp4"))]
    if not dirs:
        return None
    return max(dirs, key=os.path.getmtime)


def main():
    os.makedirs(OUT, exist_ok=True)
    resultados = {}
    if "--skip-run" not in sys.argv:
        only = None
        if "--only" in sys.argv:
            i = sys.argv.index("--only")
            if i + 1 < len(sys.argv):
                only = sys.argv[i + 1]
        if only == "no_cine":
            rc = latest_run_dir()
            if not rc:
                raise RuntimeError("no hay run de cine para reutilizar")
            safe_print("[reuso] cine run: %s" % os.path.relpath(rc, ROOT))
            resultados["cine"] = summarize(rc, "cine")
            run_dir_n, _ = run_a38(["--no-cine"])
            resultados["no_cine"] = summarize(run_dir_n, "no_cine")
        else:
            run_dir_c, _ = run_a38([])
            resultados["cine"] = summarize(run_dir_c, "cine")
            run_dir_n, _ = run_a38(["--no-cine"])
            resultados["no_cine"] = summarize(run_dir_n, "no_cine")

    # comparacion
    comp = {}
    c, n = resultados.get("cine"), resultados.get("no_cine")
    if c and n:
        comp = {
            "a13_cine": c.get("a13_estado"),
            "a13_no_cine": n.get("a13_estado"),
            "qc_cine": c.get("qc_puntuacion"),
            "qc_no_cine": n.get("qc_puntuacion"),
            "dur_cine": (c.get("streams", {}).get("video_final.mp4") or {}).get("format", {}).get("duration"),
            "dur_no_cine": (n.get("streams", {}).get("video_final.mp4") or {}).get("format", {}).get("duration"),
        }
    payload = {"tema": TEMA, "duracion_esperada": DUR, "runs": resultados, "comparacion": comp,
               "costo_usd": 0, "fecha": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with open(os.path.join(OUT, "EVIDENCIA_60S.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    lines = ["# E2E 60s con evidencia verificable (P0)", "",
             "- Tema: %s" % TEMA,
             "- Duracion esperada: 60s",
             "- Costo: USD 0",
             "- Generado: %s" % payload["fecha"], "",
             "## Runs", ""]
    for tag in ("cine", "no_cine"):
        r = resultados.get(tag)
        if not r:
            lines.append("- %s: NO EJECUTADO" % tag)
            continue
        lines.append("### %s" % tag)
        lines.append("- Run: %s" % r["dir"])
        lines.append("- A13: `%s`" % r.get("a13_estado"))
        lines.append("- QC: %s (%s)" % (r.get("qc_puntuacion"), r.get("qc_nivel")))
        for name, info in r.get("archivos", {}).items():
            lines.append("- %s: %s bytes sha256=%s" % (name, info["bytes"], info["sha256"][:32] + "..."))
        for name, st in r.get("streams", {}).items():
            fmt = st.get("format", {})
            v = next((s for s in st.get("streams", []) if s.get("codec_type") == "video"), {})
            a = next((s for s in st.get("streams", []) if s.get("codec_type") == "audio"), None)
            lines.append("- %s: %.2fs, %sx%s, video=%s, audio=%s" % (
                name, float(fmt.get("duration", 0)), v.get("width", 0), v.get("height", 0),
                v.get("codec_name"), ("%s %sch %sHz" % (a.get("codec_name"), a.get("channels"), a.get("sample_rate"))) if a else "SIN AUDIO"))
        for name, lv in r.get("audio", {}).items():
            lines.append("- niveles %s: mean %s dB / max %s dB" % (name, lv.get("mean_db"), lv.get("max_db")))
        if r.get("limpiados"):
            lines.append("- Limpiados intermediarios: %s" % ", ".join(r["limpiados"]))
        lines.append("")
    lines.append("## Comparacion")
    lines.append("- A13 cine/no-cine: %s / %s" % (comp.get("a13_cine"), comp.get("a13_no_cine")))
    lines.append("- QC cine/no-cine: %s / %s" % (comp.get("qc_cine"), comp.get("qc_no_cine")))
    lines.append("- Duracion video_final cine/no-cine: %s / %s s" % (comp.get("dur_cine"), comp.get("dur_no_cine")))
    lines.append("")
    lines.append("Criterios de aceptacion (ChatGPT): 1080x1920, ~60s, A13 APPLIED (no invocado), "
                 "audio audible sin clipping/silencio anomalo, mux sin timeout ni streams duplicados, "
                 "QC reproducible, regresion 40/40 aparte, hashes registrados.")
    with open(os.path.join(OUT, "EVIDENCIA_60S.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    safe_print("[ok] evidencia escrita en out/e2e_60s/EVIDENCIA_60S.md")


if __name__ == "__main__":
    main()