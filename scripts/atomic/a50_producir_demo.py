#!/usr/bin/env python3
"""a50_producir_demo.py - Productor de DEMOS DE PORTFOLIO para el gig G1
"AI Video Ads" (pipeline propio 100%: Pillow + Kokoro + ffmpeg + Whisper-free).
USD 0. Licencia limpia: graficos originales, voz Kokoro (Apache-2.0), sin
stock de terceros ni footage IA.

Diseno creative: out/fiverr_g1_portfolio_demos_qwen_2026-12-29.md (Qwen web).
Demo 1 "FlowSync Pro" (Tech/Consumo) - guion en ingles (buyers internacionales).

Pasos atomicos:
  1. Voz Kokoro del guion completo (en_f) -> duracion real D.
  2. SRT proporcional (a29.generar_srt con duracion de voz, fix E70.2b).
  3. Cards Pillow 1080x1920 por shot (hook/features/cta).
  4. Clips con motion (zoompan push/pan, d=1 + 'on') por shot.
  5. Montage xfade (crossdissolve) -> base.
  6. Mux voz + cama de musica (a29.mux_voz, musica_archivo).
  7. Subtitulos quemados destacados (a29.quemar_subs).
  8. QC a37 (score + gates).

Uso:
  python a50_producir_demo.py --demo 1
  python a50_producir_demo.py --demo 1 --sin-voz   (prueba rapida sin Kokoro)
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "agente_v2", "tools")
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "out", "portfolio_demos")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, TOOLS)

import importlib.util as _ilu


def _load(nombre, archivo):
    sp = _ilu.spec_from_file_location(nombre, os.path.join(TOOLS, archivo))
    mod = _ilu.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return mod


MOTOR = _load("a29_motor_render", "a29_motor_render.py")
FFMPEG = MOTOR.FFMPEG

# ---------------------------------------------------------------- spec demo 1
DEMO1 = {
    "id": "demo1_flowsync",
    "producto": "FlowSync Pro",
    "nicho": "Tech/Consumer",
    "voz_key": "en_f",
    "guion": ("Does your focus last less than your battery? "
              "FlowSync Pro adapts noise cancellation to your world. "
              "40 hours of battery. 360 degree spatial sound. "
              "Focus without limits. Link in bio."),
    "shots": [
        {"estilo": "hook", "dur_rel": 3.0, "motion": "push",
         "lineas": ["DOES YOUR FOCUS", "LAST LESS", "THAN YOUR BATTERY?"],
         "sub": "FlowSync Pro"},
        {"estilo": "features", "dur_rel": 8.0, "motion": "pan",
         "lineas": ["40H BATTERY", "ADAPTIVE ANC", "360° SPATIAL SOUND"],
         "sub": "Adapts to your world"},
        {"estilo": "cta", "dur_rel": 4.0, "motion": "push",
         "lineas": ["FlowSync Pro"], "sub": "FOCUS WITHOUT LIMITS",
         "cta": "LINK IN BIO"},
    ],
}

DEMO2 = {
    "id": "demo2_zenbrew",
    "producto": "ZenBrew",
    "nicho": "Wellness/Supplements",
    "voz_key": "en_f",
    "guion": ("Three capsules. Zero anxiety. All day long. "
              "ZenBrew combines ashwagandha and L-theanine "
              "for calm without drowsiness. "
              "Clinical evidence. Results in 7 days. "
              "Your daily ritual of calm. Order today."),
    "shots": [
        {"estilo": "hook", "dur_rel": 3.0, "motion": "push",
         "lineas": ["3 CAPSULES.", "ZERO ANXIETY.", "ALL DAY LONG."],
         "sub": "ZenBrew"},
        {"estilo": "features", "dur_rel": 8.0, "motion": "pan",
         "lineas": ["ASHWAGANDHA + L-THEANINE", "CLINICAL EVIDENCE",
                    "RESULTS IN 7 DAYS"],
         "sub": "Calm without drowsiness"},
        {"estilo": "cta", "dur_rel": 4.0, "motion": "push",
         "lineas": ["ZenBrew"], "sub": "YOUR DAILY RITUAL OF CALM",
         "cta": "ORDER TODAY"},
    ],
}

DEMO3 = {
    "id": "demo3_taskflow",
    "producto": "TaskFlow AI",
    "nicho": "B2B/SaaS Productivity",
    "voz_key": "en_m",
    "guion": ("Your team loses 15 hours a week in useless meetings. "
              "TaskFlow AI automates updates, assigns tasks by priority, "
              "and predicts blockers. 40 percent faster. "
              "Slack and Notion integration. "
              "Free trial for 14 days. No credit card."),
    "shots": [
        {"estilo": "hook", "dur_rel": 3.0, "motion": "push",
         "lineas": ["15 HOURS", "EVERY WEEK", "LOST IN MEETINGS"],
         "sub": "TaskFlow AI"},
        {"estilo": "features", "dur_rel": 8.0, "motion": "pan",
         "lineas": ["40% FASTER", "AUTO UPDATES", "SMART PREDICTIONS"],
         "sub": "Slack + Notion integration"},
        {"estilo": "cta", "dur_rel": 4.0, "motion": "push",
         "lineas": ["TaskFlow AI"], "sub": "START YOUR FREE TRIAL",
         "cta": "14 DAYS FREE"},
    ],
}

DEMOS = {"1": DEMO1, "2": DEMO2, "3": DEMO3}


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def run(cmd, timeout=600):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                       errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def font(sz, bold=False):
    from PIL import ImageFont
    for name in ("arialbd.ttf" if bold else "arial.ttf",
                 "segoeuib.ttf" if bold else "segoeui.ttf"):
        p = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def gradiente(W, H, c1, c2):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / max(1, H - 1)
        col = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=col)
    return img, d


def card_pillow(shot, out_path, W=1080, H=1920, producto="FlowSync Pro"):
    """Card vertical segun estilo: hook / features / cta."""
    from PIL import Image, ImageDraw
    estilo = shot["estilo"]
    if estilo == "hook":
        img, d = gradiente(W, H, (10, 14, 26), (24, 30, 56))
        # icono bateria (rect + punta + carga)
        bx, by, bw, bh = W // 2 - 90, 300, 180, 90
        d.rounded_rectangle([bx, by, bx + bw, by + bh], 16,
                            outline=(120, 200, 255), width=5)
        d.rectangle([bx + bw + 4, by + 25, bx + bw + 20, by + 65],
                    fill=(120, 200, 255))
        d.rectangle([bx + 12, by + 12, bx + 60, by + bh - 12],
                    fill=(255, 90, 60))
        y = 620
        for i, linea in enumerate(shot["lineas"]):
            tam = 84 if i < 2 else 92
            d.text((90, y), linea, font=font(tam, True), fill=(255, 255, 255))
            y += tam + 34
        d.rectangle([90, y + 20, 560, y + 30], fill=(255, 90, 60))
        d.text((90, y + 70), shot.get("sub", ""), font=font(44),
               fill=(150, 170, 200))
    elif estilo == "features":
        img, d = gradiente(W, H, (14, 18, 32), (20, 40, 52))
        d.text((90, 140), shot.get("sub", ""), font=font(52, True),
               fill=(120, 220, 255))
        y = 380
        iconos = ["battery", "wave", "circle"]
        for i, feat in enumerate(shot["lineas"]):
            d.rounded_rectangle([80, y, W - 80, y + 300], 28,
                                fill=(22, 30, 50), outline=(70, 110, 150),
                                width=3)
            # icono simple
            cx, cy = 200, y + 150
            ic = iconos[i % 3]
            if ic == "battery":
                d.rounded_rectangle([cx - 60, cy - 30, cx + 60, cy + 30], 10,
                                    outline=(120, 255, 170), width=4)
                d.rectangle([cx + 62, cy - 12, cx + 74, cy + 12],
                            fill=(120, 255, 170))
                d.rectangle([cx - 50, cy - 20, cx + 10, cy + 20],
                            fill=(120, 255, 170))
            elif ic == "wave":
                for k in range(7):
                    hh = 20 + 60 * abs(((k * 37) % 100) / 100.0 - 0.5) * 2
                    d.rectangle([cx - 70 + k * 22, cy - hh / 2,
                                 cx - 58 + k * 22, cy + hh / 2],
                                fill=(120, 200, 255))
            else:
                d.ellipse([cx - 60, cy - 60, cx + 60, cy + 60],
                          outline=(255, 200, 90), width=5)
                d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30],
                          outline=(255, 200, 90), width=3)
            d.text((320, y + 110), feat, font=font(56, True),
                   fill=(240, 245, 255))
            y += 360
        d.text((90, H - 220), producto, font=font(48, True),
               fill=(120, 200, 255))
    else:  # cta
        img, d = gradiente(W, H, (18, 14, 34), (40, 22, 56))
        # logo text centrado (nombre del producto del shot, no hardcodeado)
        nombre = shot["lineas"][0] if shot.get("lineas") else "SU MARCA"
        partes = nombre.split(" ", 1)
        p1 = partes[0]
        p2 = partes[1] if len(partes) > 1 else ""
        f1 = font(96 if len(p1) <= 9 else 72, True)
        w1 = d.textlength(p1, font=f1)
        d.text(((W - w1) // 2, 620), p1, font=f1, fill=(255, 255, 255))
        if p2:
            f2 = font(96 if len(p2) <= 9 else 72, True)
            w2 = d.textlength(p2, font=f2)
            d.text(((W - w2) // 2, 740), p2, font=f2, fill=(120, 200, 255))
        d.text((W // 2 - 320, 920), shot.get("sub", ""), font=font(46, True),
               fill=(220, 225, 240))
        # boton CTA
        d.rounded_rectangle([W // 2 - 260, 1120, W // 2 + 260, 1260], 70,
                            fill=(255, 90, 60))
        d.text((W // 2 - 170, 1155), shot.get("cta", "LINK IN BIO"),
               font=font(56, True), fill=(255, 255, 255))
        d.text((W // 2 - 240, 1420), "No AI actors. No AI scenes.",
               font=font(34), fill=(150, 160, 185))
        d.text((W // 2 - 200, 1480), "Your product. Our pipeline.",
               font=font(34), fill=(150, 160, 185))
    img.save(out_path, "PNG")
    return out_path


def clip_motion(card_path, out_mp4, dur, motion="push", fps=25):
    """Imagen estatica -> clip con motion (zoompan d=1 + 'on')."""
    frames = max(1, int(round(dur * fps)))
    if motion == "pan":
        z = "1.08"
        x = "(iw-iw/zoom)*on/%d" % frames
        y = "ih/2-(ih/zoom/2)"
    else:  # push
        z = "min(1.12, 1+0.0011*on)"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"
    vf = ("scale=1080:1920,zoompan=z='%s':x='%s':y='%s':d=1:s=1080x1920:fps=%d,"
          "format=yuv420p" % (z, x, y, fps))
    rc, log = run([FFMPEG, "-y", "-loop", "1", "-t", str(dur), "-i", card_path,
                   "-vf", vf, "-r", str(fps), "-c:v", "libx264",
                   "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                   "-an", out_mp4], timeout=300)
    ok = rc == 0 and os.path.isfile(out_mp4) and os.path.getsize(out_mp4) > 5000
    return ok, log[-300:]


def xfade_montage(clips, out_mp4, fade=0.5, fps=25):
    """Montage xfade chain (estilo a48)."""
    n = len(clips)
    durs = []
    for c in clips:
        d = MOTOR.duracion(c)
        durs.append(d if d > 0 else 4.0)
    inputs = []
    for c in clips:
        inputs += ["-i", c]
    parts = []
    for k in range(n):
        parts.append("[%d:v]fps=%d,scale=1080:1920,setsar=1,format=yuv420p[v%d]"
                     % (k, fps, k))
    acc = 0.0
    prev = "v0"
    for k in range(1, n):
        acc += durs[k - 1]
        off = round(acc - fade * k, 3)
        out_lbl = "vout" if k == n - 1 else "x%d" % k
        parts.append("[%s][v%d]xfade=transition=fade:duration=%s:offset=%s[%s]"
                     % (prev, k, fade, off, out_lbl))
        prev = out_lbl
    total = round(sum(durs) - fade * (n - 1), 3)
    cmd = [FFMPEG, "-y"] + inputs + [
        "-filter_complex", ";".join(parts), "-map", "[%s]" % prev,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(fps), "-t", str(total), out_mp4]
    rc, log = run(cmd, timeout=900)
    ok = rc == 0 and os.path.isfile(out_mp4) and os.path.getsize(out_mp4) > 5000
    return ok, log[-300:], total


def producir(spec, sin_voz=False):
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    d = os.path.join(OUT, "run_%s" % run_id)
    os.makedirs(d, exist_ok=True)
    res = {"run_id": run_id, "demo": spec["id"], "pasos": {}}

    # 1) Voz Kokoro
    voz_mp3 = os.path.join(d, "voz.mp3")
    if sin_voz:
        res["voz_fuente"] = "silencio_demo"
        dur_voz = sum(s["dur_rel"] for s in spec["shots"])
    else:
        MOTOR.generar_voz(spec["guion"], voz_mp3, spec["voz_key"])
        dur_voz = MOTOR.duracion(voz_mp3)
        res["voz_fuente"] = getattr(MOTOR, "ULTIMA_VOZ_FUENTE", "?")
        if dur_voz <= 0:
            dur_voz = sum(s["dur_rel"] for s in spec["shots"])
    res["dur_voz"] = round(dur_voz, 2)
    print(safe("[1] Voz: %.2fs (fuente=%s)" % (dur_voz, res["voz_fuente"])))

    # 2) SRT proporcional
    srt = os.path.join(d, "subtitulos.srt")
    MOTOR.generar_srt(spec["guion"], srt, dur_voz, tipo="destacados")
    res["pasos"]["srt"] = "OK" if os.path.isfile(srt) else "FALLO"

    # 3+4) Cards + clips con motion (duracion proporcional al guion)
    total_rel = sum(s["dur_rel"] for s in spec["shots"])
    clips = []
    for i, shot in enumerate(spec["shots"], 1):
        dur_i = max(1.5, dur_voz * shot["dur_rel"] / total_rel)
        card = os.path.join(d, "card_%d.png" % i)
        card_pillow(shot, card, producto=spec.get("producto", "FlowSync Pro"))
        clip = os.path.join(d, "clip_%d.mp4" % i)
        ok, log = clip_motion(card, clip, dur_i, shot.get("motion", "push"))
        if not ok:
            # fallback estatico (sin motion)
            rc, _ = run([FFMPEG, "-y", "-loop", "1", "-t", str(dur_i),
                         "-i", card, "-c:v", "libx264", "-t", str(dur_i),
                         "-pix_fmt", "yuv420p", "-r", "25", clip], timeout=120)
            ok = rc == 0 and os.path.isfile(clip)
        clips.append(clip)
        print(safe("[3.%d] %s clip %.1fs motion=%s ok=%s" % (
            i, shot["estilo"], dur_i, shot.get("motion", "push"), ok)))
    res["pasos"]["clips"] = "%d/%d" % (len(clips), len(spec["shots"]))

    # 5) Montage xfade
    base = os.path.join(d, "base.mp4")
    ok, log, total = xfade_montage(clips, base)
    res["pasos"]["montage"] = "OK" if ok else "FALLO " + log[:100]
    print(safe("[5] Montage: %s (%.1fs)" % (res["pasos"]["montage"], total)))
    if not ok:
        return res

    # 6) Mux voz + musica
    final = os.path.join(d, "video_final.mp4")
    musica = os.path.join(ROOT, "public", "music.wav")
    if not os.path.isfile(musica):
        musica = None
    if sin_voz:
        shutil.copy(base, final)
        res["pasos"]["mux"] = "SIN_VOZ"
    else:
        try:
            MOTOR.mux_voz(base, voz_mp3, final, musica_baja=True,
                          musica_tipo="original", musica_archivo=musica)
            res["pasos"]["mux"] = "OK"
        except Exception as e:
            shutil.copy(base, final)
            res["pasos"]["mux"] = "FALLO " + safe(str(e))[:60]
    print(safe("[6] Mux: %s" % res["pasos"]["mux"]))

    # 7) Subtitulos quemados
    final_subs = os.path.join(d, "video_final_subs.mp4")
    try:
        if os.path.isfile(srt):
            MOTOR.quemar_subs(final, srt, final_subs, tipo="destacados")
        if os.path.isfile(final_subs) and os.path.getsize(final_subs) > 5000:
            os.replace(final_subs, final)
            res["pasos"]["subtitulos"] = "APPLIED"
        else:
            res["pasos"]["subtitulos"] = "FAILED_FALLBACK"
    except Exception:
        res["pasos"]["subtitulos"] = "FAILED_FALLBACK"
    print(safe("[7] Subs: %s" % res["pasos"]["subtitulos"]))

    # 8) QC a37
    try:
        CC = _load("a37_control_calidad", "a37_control_calidad.py")
        informe, qc_path = CC.evaluar(final, srt_path=srt,
                                      voz_fuente=res.get("voz_fuente"))
        res["qc"] = {"puntuacion": informe.get("puntuacion"),
                     "nivel": informe.get("nivel"),
                     "listo_para_publicar": informe.get("listo_para_publicar"),
                     "informe": qc_path}
        print(safe("[8] QC a37: %s/100 %s listo=%s" % (
            informe.get("puntuacion"), informe.get("nivel"),
            informe.get("listo_para_publicar"))))
    except Exception as e:
        res["qc"] = {"error": safe(str(e))[:120]}
        print(safe("[8] QC fallo: %s" % safe(str(e))[:80]))

    res["video_final"] = final
    res["tamano_bytes"] = os.path.getsize(final) if os.path.isfile(final) else 0
    res["duracion_final"] = round(MOTOR.duracion(final), 2) if os.path.isfile(final) else 0
    resumen = os.path.join(d, "resumen.json")
    with open(resumen, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(safe("\nDEMO LISTO: %s (%.1fs, %d bytes)" % (
        final, res["duracion_final"], res["tamano_bytes"])))
    return res


def main():
    ap = argparse.ArgumentParser(description="Productor de demos portfolio G1")
    ap.add_argument("--demo", default="1", help="Numero de demo (1)")
    ap.add_argument("--sin-voz", action="store_true",
                    help="Prueba rapida sin Kokoro (silencio)")
    a = ap.parse_args()
    spec = DEMOS.get(a.demo)
    if not spec:
        print(safe("Demo %s no existe. Disponibles: %s" % (a.demo, list(DEMOS))))
        return 2
    res = producir(spec, sin_voz=a.sin_voz)
    return 0 if res.get("video_final") else 1


if __name__ == "__main__":
    raise SystemExit(main())
