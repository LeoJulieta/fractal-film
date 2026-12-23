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
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import audio_validacion  # validacion de audio por contenido (ffmpeg)

# E70.1b (ChatGPT 2026-12-22): gate de derechos de voz. Fuente unica de
# verdad en a29 (VOZ_AUTORIZADA_COMERCIAL); si el import falla se usa esta
# copia fail-safe (misma definicion) para no romper el QC.
try:
    import a29_motor_render as _a29
    VOZ_AUTORIZADA_COMERCIAL = _a29.VOZ_AUTORIZADA_COMERCIAL
except Exception:
    VOZ_AUTORIZADA_COMERCIAL = ("kokoro", "sintetico_ffmpeg",
                                "sintetico_ffmpeg_fallback", "silencio")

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


def puntuar_calidad(video_info, planos_json=None, audio_info=None):
    """
    Puntuacion 0-100 en dos dimensiones separadas:
      visual_tecnico 0-60
      audio_integridad 0-40 (viene de audio_validacion)
    La aplicacion de A13 y la validez comercial son GATES separados,
    no suman a la puntuacion (evita inflar el score con lo que no es calidad).
    """
    if audio_info is None:
        audio_info = {"subscore": 0, "estado": "FALLA",
                      "detalles": ["sin analisis de audio"]}
    audio = int(audio_info.get("subscore", 0) or 0)
    visual = 0
    detalles = []

    # ---- VISUAL TECNICO (0-60) ----
    # 1. Video existe y es valido (20 pts)
    if video_info["existe"] and video_info["duracion"] > 0:
        visual += 20
        detalles.append("Video valido con duracion %.1fs" % video_info["duracion"])
    else:
        detalles.append("FALLA: video no existe o sin duracion")

    # 2. Resolucion vertical 1080x1920 (15 pts)
    if video_info["ancho"] == 1080 and video_info["alto"] == 1920:
        visual += 15
        detalles.append("Resolucion vertical 1080x1920 (Shorts)")
    elif video_info["ancho"] > 0 and video_info["alto"] > 0:
        visual += 8
        detalles.append("Resolucion %dx%d (no es vertical 1080x1920)"
                        % (video_info["ancho"], video_info["alto"]))
    else:
        detalles.append("FALLA: no se pudo medir resolucion")

    # 3. Tamano razonable / no video vacio (5 pts)
    if video_info["tamano"] > 50000:
        visual += 5
        detalles.append("Tamano razonable: %.1f KB" % (video_info["tamano"] / 1024))
    else:
        detalles.append("FALLA: video muy pequeno (%.1f KB)" % (video_info["tamano"] / 1024))

    # 4. Codecs correctos (10 pts)
    if video_info["codec_video"] == "h264" and video_info["codec_audio"] == "aac":
        visual += 10
        detalles.append("Codecs H264/AAC (estandar web)")
    else:
        detalles.append("Codecs: v=%s a=%s"
                        % (video_info["codec_video"], video_info["codec_audio"]))

    # 5. Consistencia con planos (10 pts)
    if planos_json:
        try:
            with open(planos_json, "r", encoding="utf-8") as f:
                planos = json.load(f)
            dur_planos = sum(p.get("duracion", 0) for p in planos.get("planos", []))
            dur_video = video_info["duracion"]
            if abs(dur_video - dur_planos) < 2:
                visual += 10
                detalles.append("Duracion coincide con storyboard (%.1fs vs %.1fs)"
                                % (dur_video, dur_planos))
            else:
                visual += 5
                detalles.append("Duracion difiere del storyboard (%.1fs vs %.1fs)"
                                % (dur_video, dur_planos))
        except Exception:
            visual += 5
            detalles.append("No se pudo verificar consistencia con storyboard")
    else:
        visual += 10
        detalles.append("Sin storyboard para verificar consistencia")

    # ---- AUDIO INTEGRIDAD (0-40) ----
    if audio_info.get("subscore", 0) > 0:
        detalles.extend(audio_info.get("detalles", []))
    else:
        detalles.append("FALLA: audio no validado o ausente")

    return visual + audio, detalles, visual


def evaluar(video_path, planos_path=None, breve_path=None, a13=None,
            srt_path=None, voz_fuente=None):
    """Evaluacion completa de calidad.

    a13: opcional dict con estado/evidencia de A13 (gate separado, no suma al score).
    srt_path: opcional .srt del guion -> gate de sincronia voz/subtitulo
    (informativo, no suma al score 0-100).
    voz_fuente: opcional, fuente de la voz (E70.1b). Si se provee y NO esta
    en VOZ_AUTORIZADA_COMERCIAL (ej. edge_tts), bloquea listo_para_publicar
    aunque el score sea alto. Si no se provee, el gate queda NO_EVALUADO y
    no altera el score (compatibilidad con llamadas sin fuente).
    """
    video_info = analizar_video(video_path)
    audio_info = audio_validacion.analizar_audio(
        video_path, video_info.get("duracion"), srt_path=srt_path)
    score, detalles, visual = puntuar_calidad(video_info, planos_path, audio_info)

    # Nivel de calidad (solo visual + audio; A13 y comercial son gates aparte)
    if score >= 90:
        nivel = "EXCELENTE (produccion publicitaria)"
    elif score >= 75:
        nivel = "BUENO (listo para publicar)"
    elif score >= 50:
        nivel = "ACEPTABLE (necesita revision menor)"
    else:
        nivel = "BAJO (no listo, requiere re-trabajo)"

    if a13 is None:
        a13_rep = {"estado": "NO_PROVIDIDO",
                   "nota": "A13 se evalua en el orquestador (a38); no suma al score"}
    else:
        a13_rep = a13

    # Gate de voz/subtitulo (informativo, no suma al score).
    # Correccion P1 ChatGPT 2026-12-21: distinguir validacion TEMPORAL
    # (cues dentro de duracion, tolerancia, silencios) de sincronia
    # ACOUSTICA real (alineacion palabra-audio, requiere ASR -> NO_VALIDADO).
    subs = audio_info.get("subs_sync")
    acustico = {"estado": "NO_VALIDADO",
                "nota": "requiere ASR/alineacion forzada; no implementado. "
                        "No afirmar alineacion palabra-audio."}
    if not srt_path:
        subs_gate = {"estado": "NO_EVALUADO", "nota": "sin srt_path",
                     "validacion_temporal": "NO_EVALUADO",
                     "sincronia_acustica": acustico}
    elif subs and subs.get("presente"):
        subs_gate = {
            "estado": "OK" if subs.get("ok") else "FALLA",
            "validacion_temporal": subs.get("tipo_validacion",
                                            "TEMPORAL_VALIDATED"),
            "sincronia_acustica": acustico,
            "cues": subs.get("cues", 0),
            "cues_fuera_audio": subs.get("cues_fuera_audio", 0),
            "pct_cue_en_silencio": subs.get("pct_cue_en_silencio", 0),
            "motivo": subs.get("motivo"),
        }
    else:
        subs_gate = {"estado": "FALLA", "motivo": "SRT ilegible o sin cues",
                     "validacion_temporal": "FALLA",
                     "sincronia_acustica": acustico}

    # Gate de voz E70.1b (ChatGPT 2026-12-22): toda pieza con fuente de voz
    # no autorizada para uso comercial (edge_tts) o desconocida NO puede
    # quedar "listo_para_publicar". Protege contra cadena incoherente.
    if voz_fuente is None:
        voz_gate = {"estado": "NO_EVALUADO",
                    "nota": "sin voz_fuente; gate no altera la decision",
                    "fuente": None, "autorizada_comercial": None}
    else:
        autorizada = voz_fuente in VOZ_AUTORIZADA_COMERCIAL
        voz_gate = {
            "estado": "OK" if autorizada else "FALLA",
            "fuente": voz_fuente,
            "autorizada_comercial": autorizada,
            "motivo": None if autorizada else
                      "fuente de voz no autorizada comercialmente "
                      "(regenerar con Kokoro/sintetico autorizado)",
        }

    informe = {
        "id": datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6],
        "fecha": datetime.now().isoformat(),
        "video": video_path,
        "video_info": video_info,
        "puntuacion": score,
        "nivel": nivel,
        "dimensiones": {
            "visual_tecnico": visual,
            "audio_integridad": int(audio_info.get("subscore", 0) or 0),
            "aplicacion_a13": "GATE SEPARADO",
            "comercial": "PENDIENTE_HUMANO",
        },
        "audio": audio_info,
        "aplicacion_a13": a13_rep,
        "sincronia_subs": subs_gate,
        "voz_derechos": voz_gate,
        "detalles": detalles,
        "planos_verificados": bool(planos_path),
        "breve_verificado": bool(breve_path),
        "listo_para_publicar": (score >= 75
                                and voz_gate.get("estado") != "FALLA"
                                and audio_info.get("estado") == "OK"),
        "recomendaciones": [],
    }

    # Recomendaciones segun puntaje y audio
    if score < 100:
        if video_info["ancho"] != 1080 or video_info["alto"] != 1920:
            informe["recomendaciones"].append("Corregir resolucion a 1080x1920 vertical")
        if not audio_info.get("tiene_audio"):
            informe["recomendaciones"].append("Agregar pista de audio (voz + musica)")
        elif audio_info.get("estado") != "OK":
            for d in audio_info.get("detalles", []):
                if d.startswith("FALLA"):
                    informe["recomendaciones"].append(d)
        if video_info["tamano"] < 50000:
            informe["recomendaciones"].append("Aumentar calidad de render (video muy pequeno)")
        if score < 75:
            informe["recomendaciones"].append("Revisar storyboard y consistencia de planos")
        if not informe["recomendaciones"]:
            informe["recomendaciones"].append("Revisar detalles menores antes de publicar")

    # Gate de subs: recomendacion siempre visible aunque el score sea 100
    if voz_gate.get("estado") == "FALLA":
        informe["recomendaciones"].append(
            "VOZ NO AUTORIZADA COMERCIAL (fuente=%s): bloqueado para "
            "publicar - regenerar con Kokoro" % voz_gate.get("fuente"))
    if subs_gate.get("estado") == "FALLA":
        informe["recomendaciones"].append(
            "Subtitulos desfasados respecto a la voz (%s)"
            % (subs_gate.get("motivo") or "revisar timestamps SRT"))
    elif subs_gate.get("estado") == "OK":
        informe["recomendaciones"].append(
            "Validacion TEMPORAL voz/sub OK (%d cues, %.0f%% en silencio) - "
            "sincronia acustica NO_VALIDADA"
            % (subs_gate.get("cues", 0),
               (subs_gate.get("pct_cue_en_silencio") or 0) * 100))

    out_path = os.path.join(OUT, "calidad_%s.json" % informe["id"])
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)

    print(safe("CALIDAD: %s/100 - %s (%s)" % (score, nivel, out_path)))
    print(safe("  Voz/sub (TEMPORAL): %s | acustica: NO_VALIDADO"
               % subs_gate.get("estado")))
    print(safe("  Voz derechos: %s (fuente=%s)"
               % (voz_gate.get("estado"), voz_gate.get("fuente"))))
    for d in detalles:
        print("  - %s" % d)
    return informe, out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, help="Ruta al video renderizado")
    ap.add_argument("--planos", default=None, help="Ruta al JSON de planos (montaje)")
    ap.add_argument("--breve", default=None, help="Ruta al brief creativo (opcional)")
    ap.add_argument("--srt", default=None, help="SRT opcional (gate sincronia voz/sub)")
    ap.add_argument("--voz-fuente", default=None,
                    help="E70.1b: fuente de la voz (kokoro/edge_tts/...) "
                         "para el gate de derechos de voz")
    a = ap.parse_args()
    informe, path = evaluar(a.video, a.planos, a.breve, srt_path=a.srt,
                            voz_fuente=a.voz_fuente)
    return 0 if informe["listo_para_publicar"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
