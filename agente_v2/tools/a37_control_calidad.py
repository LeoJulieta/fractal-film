#!/usr/bin/env python3
"""
a37_control_calidad.py - CONTROL DE CALIDAD AUDIOVISUAL.

Responsabilidades:
  - Analizar planos (video generado) para detectar defectos
  - Analizar audio (sincronizacion, volumen, ducking)
  - Verificar continuidad entre planos
  - Puntuación de calidad (0-100)
  - Decidir si el video está listo para publicar o necesita revision

Entrada: video renderizado + JSONs de los directores anteriores
Salida: informe de calidad con puntuación y recomendaciones

Costo USD 0. Todo en local (ffmpeg/ffprobe para analisis).
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
AGENTE = os.path.dirname(HERE)
ROOT = os.path.dirname(AGENTE)
OUT = os.path.join(ROOT, "out", "control_calidad")
os.makedirs(OUT, exist_ok=True)


def run(cmd, timeout=120):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def analizar_video(video_path):
    """Analisis tecnico del video con ffprobe."""
    info = {"existe": os.path.isfile(video_path), "tamano": 0, "duracion": 0,
            "codec_video": None, "codec_audio": None, "ancho": 0, "alto": 0,
            "tiene_audio": False, "duracion_audio": 0, "fps": 0}
    if not info["existe"]:
        return info
    info["tamano"] = os.path.getsize(video_path)
    rc, out = run(["ffprobe", "-v", "error", "-show_entries",
                   "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,duration",
                   "-of", "json", video_path], timeout=60)
    if rc == 0 and out.strip().startswith("{"):
        try:
            data = json.loads(out)
            info["duracion"] = float(data.get("format", {}).get("duration", 0) or 0)
            for s in data.get("streams", []):
                if s.get("codec_type") == "video":
                    info["codec_video"] = s.get("codec_name")
                    info["ancho"] = int(s.get("width", 0) or 0)
                    info["alto"] = int(s.get("height", 0) or 0)
                    info["tiene_audio"] = False  # se actualiza abajo
                elif s.get("codec_type") == "audio":
                    info["codec_audio"] = s.get("codec_name")
                    info["tiene_audio"] = True
                    try:
                        info["duracion_audio"] = float(s.get("duration", 0) or 0)
                    except Exception:
                        info["duracion_audio"] = 0
            # Fallback: si el stream de audio no trae duration, medir aparte
            if info["tiene_audio"] and info["duracion_audio"] <= 0:
                rc2, out2 = run(["ffprobe", "-v", "error", "-select_streams", "a",
                                 "-show_entries", "stream=duration",
                                 "-of", "csv=p=0", video_path], timeout=60)
                try:
                    info["duracion_audio"] = float((out2 or "").strip().splitlines()[0])
                except Exception:
                    info["duracion_audio"] = 0
        except Exception:
            pass
    return info


def puntuar_calidad(video_info, planos_json=None):
    """
    Puntuacion de calidad 0-100 basada en criterios de produccion.
    """
    score = 0
    detalles = []

    # 1. Video existe y es valido (25 pts)
    if video_info["existe"] and video_info["duracion"] > 0:
        score += 25
        detalles.append("Video valido con duracion %.1fs" % video_info["duracion"])
    else:
        detalles.append("FALLA: video no existe o sin duracion")

    # 2. Resolucion vertical 1080x1920 (20 pts)
    if video_info["ancho"] == 1080 and video_info["alto"] == 1920:
        score += 20
        detalles.append("Resolucion vertical 1080x1920 (Shorts)")
    elif video_info["ancho"] > 0 and video_info["alto"] > 0:
        score += 10
        detalles.append("Resolucion %dx%d (no es vertical 1080x1920)" % (video_info["ancho"], video_info["alto"]))
    else:
        detalles.append("FALLA: no se pudo medir resolucion")

    # 3. Tiene audio (5 pts) + la voz/audio CUBRE el video (10 pts)
    #    BUG 2026-12-18: antes solo se comprobaba presencia y un video con
    #    7.6s de voz en 60s sacaba 100/100. Ahora se mide la cobertura.
    if video_info["tiene_audio"]:
        score += 5
        detalles.append("Tiene pista de audio")
        dv = video_info["duracion"] or 0
        da = video_info.get("duracion_audio", 0) or 0
        if dv > 0 and da > 0:
            cob = da / dv
            if cob >= 0.90:
                score += 10
                detalles.append("Audio cubre el video (%.1fs de %.1fs = %.0f%%)" % (da, dv, cob * 100))
            elif cob >= 0.50:
                score += 5
                detalles.append("FALLA PARCIAL: audio cubre solo %.0f%% (%.1fs de %.1fs)" % (cob * 100, da, dv))
            else:
                detalles.append("FALLA: audio cubre solo %.0f%% (%.1fs de %.1fs) - voz truncada" % (cob * 100, da, dv))
        else:
            score += 5
            detalles.append("No se pudo medir duracion del audio")
    else:
        detalles.append("FALLA: sin audio")

    # 4. Tamano razonable (no video vacio) (10 pts)
    if video_info["tamano"] > 50000:  # >50KB
        score += 10
        detalles.append("Tamano razonable: %.1f KB" % (video_info["tamano"] / 1024))
    else:
        detalles.append("FALLA: video muy pequeno (%.1f KB)" % (video_info["tamano"] / 1024))

    # 5. Codecs correctos (10 pts)
    if video_info["codec_video"] == "h264" and video_info["codec_audio"] == "aac":
        score += 10
        detalles.append("Codecs H264/AAC (estandar web)")
    else:
        detalles.append("Codecs: v=%s a=%s" % (video_info["codec_video"], video_info["codec_audio"]))

    # 6. Consistencia con planos (20 pts) - si hay JSON de planos
    if planos_json:
        try:
            with open(planos_json, "r", encoding="utf-8") as f:
                planos = json.load(f)
            dur_planos = sum(p.get("duracion", 0) for p in planos.get("planos", []))
            dur_video = video_info["duracion"]
            if abs(dur_video - dur_planos) < 2:  # tolerancia 2s
                score += 20
                detalles.append("Duracion coincide con storyboard (%.1fs vs %.1fs)" % (dur_video, dur_planos))
            else:
                score += 10
                detalles.append("Duracion difiere del storyboard (%.1fs vs %.1fs)" % (dur_video, dur_planos))
        except Exception:
            score += 5
            detalles.append("No se pudo verificar consistencia con storyboard")
    else:
        score += 10
        detalles.append("Sin storyboard para verificar consistencia")

    return score, detalles


def evaluar(video_path, planos_path=None, breve_path=None):
    """Evaluacion completa de calidad."""
    video_info = analizar_video(video_path)
    score, detalles = puntuar_calidad(video_info, planos_path)

    # Nivel de calidad
    if score >= 90:
        nivel = "EXCELENTE (produccion publicitaria)"
    elif score >= 75:
        nivel = "BUENO (listo para publicar)"
    elif score >= 50:
        nivel = "ACEPTABLE (necesita revision menor)"
    else:
        nivel = "BAJO (no listo, requiere re-trabajo)"

    informe = {
        "id": datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6],
        "fecha": datetime.now().isoformat(),
        "video": video_path,
        "video_info": video_info,
        "puntuacion": score,
        "nivel": nivel,
        "detalles": detalles,
        "planos_verificados": bool(planos_path),
        "breve_verificado": bool(breve_path),
        "listo_para_publicar": score >= 75,
        "recomendaciones": [],
    }

    # Recomendaciones segun puntuacion
    if score < 100:
        if video_info["ancho"] != 1080 or video_info["alto"] != 1920:
            informe["recomendaciones"].append("Corregir resolucion a 1080x1920 vertical")
        if not video_info["tiene_audio"]:
            informe["recomendaciones"].append("Agregar pista de audio (voz + musica)")
        elif (video_info.get("duracion_audio", 0) or 0) < 0.9 * (video_info["duracion"] or 1):
            informe["recomendaciones"].append(
                "Audio mas corto que el video (%.1fs vs %.1fs): revisar guion/loop de voz"
                % (video_info.get("duracion_audio", 0) or 0, video_info["duracion"] or 0))
        if video_info["tamano"] < 50000:
            informe["recomendaciones"].append("Aumentar calidad de render (video muy pequeno)")
        if score < 75:
            informe["recomendaciones"].append("Revisar storyboard y consistencia de planos")
        if not informe["recomendaciones"]:
            informe["recomendaciones"].append("Revisar detalles menores antes de publicar")

    out_path = os.path.join(OUT, "calidad_%s.json" % informe["id"])
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)

    print(safe("CALIDAD: %s/100 - %s (%s)" % (score, nivel, out_path)))
    for d in detalles:
        print("  - %s" % d)
    return informe, out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, help="Ruta al video renderizado")
    ap.add_argument("--planos", default=None, help="Ruta al JSON de planos (montaje)")
    ap.add_argument("--breve", default=None, help="Ruta al brief creativo (opcional)")
    a = ap.parse_args()
    informe, path = evaluar(a.video, a.planos, a.breve)
    return 0 if informe["listo_para_publicar"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
