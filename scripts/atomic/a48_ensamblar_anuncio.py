#!/usr/bin/env python3
"""a48_ensamblar_anuncio.py - E73.2: ensamblador de anuncios desde clips
generados (Google Vids/Flow) con ffmpeg puro. USD 0.

Pipeline:
  1. Lee clips (ruta, trim inicio/duracion por clip).
  2. Normaliza (fps, escala, pix_fmt) y recorta cada clip.
  3. Montage con xfade (crossdissolve) entre clips + fade in/out general.
  4. Audio: acrossfade sincronizado + afade general (usa el audio generado
     de los clips de Vids; si un clip no trae audio, genera silencio).
  5. Manifiesto JSON de procedencia (E73.2: resolucion/duracion/fps/códec).

Uso:
  python a48_ensamblar_anuncio.py --demo
  python a48_ensamblar_anuncio.py --clips a.mp4 b.mp4 --trim-start 2 --trim-dur 4 \
      --fade 0.5 --out anuncio.mp4 --manifest manifest.json

Costo USD 0. Solo ffmpeg local. Fail-soft: clips sin audio -> silencio.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CLIPS_DIR = os.path.join(ROOT, "out", "e73_flow", "clips")
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def run(cmd, timeout=900):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                       errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def probe(path):
    """Metadatos de un clip (E73.2 manifiesto)."""
    rc, out = run([FFPROBE, "-v", "error",
                   "-show_entries",
                   "stream=codec_type,codec_name,width,height,r_frame_rate,duration",
                   "-show_entries", "format=duration,size",
                   "-of", "json", path])
    info = {"path": path, "ok": rc == 0}
    if rc == 0:
        try:
            data = json.loads(out)
            streams = data.get("streams", [])
            info["video"] = next((s for s in streams
                                  if s.get("codec_type") == "video"), {})
            info["audio"] = next((s for s in streams
                                  if s.get("codec_type") == "audio"), None)
            info["duration"] = float(
                (data.get("format", {}) or {}).get("duration", 0) or 0)
            info["size"] = int((data.get("format", {}) or {}).get("size", 0) or 0)
        except Exception as e:
            info["ok"] = False
            info["error"] = str(e)
    return info


def has_audio(path):
    rc, out = run([FFPROBE, "-v", "error", "-select_streams", "a",
                   "-show_entries", "stream=codec_name", "-of", "csv=p=0", path])
    return rc == 0 and out.strip() != ""


def ensamblar(clips, trim_start, trim_dur, fade, out_path, manifest_path,
              fps=30, scale="720:1280"):
    """Ensambla el anuncio. clips: lista de rutas. Devuelve (ok, info)."""
    infos = [probe(c) for c in clips]
    n = len(clips)
    if n == 0:
        return False, {"error": "sin clips"}
    # Normalizar duracion real de cada entrada tras trim (algunos clips pueden
    # ser mas cortos que trim_start+trim_dur).
    durs = []
    for i, inf in enumerate(infos):
        d = inf.get("duration", 0) or 0
        avail = max(0.0, d - trim_start)
        durs.append(min(trim_dur, avail) if avail > 0.5 else trim_dur)
    # Offsets de xfade: offset_k = suma(durs[0..k]) - fade*(k+1)
    offsets = []
    acc = 0.0
    for k in range(n - 1):
        acc += durs[k]
        offsets.append(round(acc - fade * (k + 1), 3))
    total = round(sum(durs) - fade * (n - 1), 3)

    inputs = []
    for c in clips:
        inputs += ["-ss", str(trim_start), "-t", str(trim_dur), "-i", c]
    # Video: normalizar + xfade en cadena + fades general
    vf_parts = []
    for k in range(n):
        vf_parts.append("[%d:v]fps=%d,scale=%s:force_original_aspect_ratio=decrease,"
                        "pad=%s:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p[v%d]"
                        % (k, fps, scale, scale, k))
    prev = "v0"
    for k in range(1, n):
        out_lbl = "vout" if k == n - 1 else "x%d" % k
        vf_parts.append("[%s][v%d]xfade=transition=fade:duration=%s:offset=%s[%s]"
                        % (prev, k, fade, offsets[k - 1], out_lbl))
        prev = out_lbl
    fade_out_st = round(max(0.0, total - fade), 3)
    vf_parts.append("[%s]fade=t=in:st=0:d=%s,fade=t=out:st=%s:d=%s[vfinal]"
                    % (prev, fade, fade_out_st, fade))
    # Audio: cada entrada con su audio o silencio si no lo trae
    af_parts = []
    for k in range(n):
        if has_audio(clips[k]):
            af_parts.append("[%d:a]aformat=sample_rates=48000:channel_layouts=stereo[a%d]"
                            % (k, k))
        else:
            af_parts.append("anullsrc=r=48000:cl=stereo,atrim=0=%s[a%d]"
                            % (durs[k], k))
    prev_a = "a0"
    for k in range(1, n):
        out_lbl = "aout" if k == n - 1 else "ax%d" % k
        af_parts.append("[%s][a%d]acrossfade=d=%s:c1=tri:c2=tri[%s]"
                        % (prev_a, k, fade, out_lbl))
        prev_a = out_lbl
    af_parts.append("[%s]afade=t=in:st=0:d=%s,afade=t=out:st=%s:d=%s[afinal]"
                    % (prev_a, fade, fade_out_st, fade))

    filter_complex = ";".join(vf_parts + af_parts)
    cmd = [FFMPEG, "-y"] + inputs + [
        "-filter_complex", filter_complex,
        "-map", "[vfinal]", "-map", "[afinal]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(fps),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-t", str(total), out_path]
    rc, log = run(cmd, timeout=1800)
    ok = rc == 0 and os.path.isfile(out_path) and os.path.getsize(out_path) > 10000
    info = {"rc": rc, "ok": ok, "total_dur": total, "clips": n,
            "trim_start": trim_start, "trim_dur": trim_dur, "fade": fade,
            "log_tail": log[-400:] if not ok else ""}
    # Manifiesto E73.2 (procedencia)
    manifest = {
        "version": "1.0.0",
        "fecha": datetime.now().isoformat(),
        "tipo": "anuncio_ensamblado",
        "salida": out_path,
        "duracion_total": total,
        "fps": fps, "escala": scale,
        "transicion": "xfade fade d=%s" % fade,
        "clips": [{"src": infos[k].get("path"),
                   "procedencia": "google_vids_omni_free_tier" if "vids" in os.path.basename(clips[k]).lower() else "google_flow_omni_flash_free",
                   "licencia_nota": "contenido generado con modelo gratis de Google; verificar terminos de uso comercial de Google Vids/Flow free tier antes de venta",
                   "metadata": {kk: vv for kk, vv in infos[k].items() if kk != "path"}}
                  for k in range(n)],
        "costo_usd": 0,
    }
    if manifest_path:
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
        info["manifest"] = manifest_path
    return ok, info


def main():
    ap = argparse.ArgumentParser(description="Ensamblador de anuncios (E73.2)")
    ap.add_argument("--clips", nargs="*", default=None, help="Rutas de clips")
    ap.add_argument("--trim-start", type=float, default=2.0)
    ap.add_argument("--trim-dur", type=float, default=4.0)
    ap.add_argument("--fade", type=float, default=0.5)
    ap.add_argument("--out", default=None)
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--demo", action="store_true",
                    help="Usa las 5 escenas verticales de E73.1")
    a = ap.parse_args()
    if a.demo or not a.clips:
        clips = [os.path.join(CLIPS_DIR, f) for f in (
            "vids_vertical_escena1_v1.mp4",
            "vids_vertical_escena2.mp4",
            "vids_vertical_escena3.mp4",
            "vids_vertical_escena4.mp4",
            "vids_vertical_escena5.mp4")]
        clips = [c for c in clips if os.path.isfile(c)]
        if not clips:
            print(safe("ERROR: no hay clips demo en %s" % CLIPS_DIR))
            return 2
        out = a.out or os.path.join(ROOT, "out", "e73_flow",
                                    "anuncio_automotriz_v1.mp4")
        manifest = a.manifest or os.path.join(ROOT, "out", "e73_flow",
                                              "manifest_anuncio_v1.json")
    else:
        out = a.out or os.path.join(os.getcwd(), "anuncio.mp4")
        manifest = a.manifest
        clips = a.clips
    print(safe("[a48] Ensamblando %d clips (trim %.1fs+%ds, fade %.1fs)..."
               % (len(clips), a.trim_start, a.trim_dur, a.fade)))
    ok, info = ensamblar(clips, a.trim_start, a.trim_dur, a.fade, out, manifest)
    if ok:
        size = os.path.getsize(out)
        print(safe("[a48] OK: %s (%.1fs, %d bytes)" % (out, info["total_dur"], size)))
        if manifest:
            print(safe("[a48] Manifiesto: %s" % manifest))
        return 0
    print(safe("[a48] FALLO rc=%s: %s" % (info.get("rc"), info.get("log_tail", "")[:300])))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
