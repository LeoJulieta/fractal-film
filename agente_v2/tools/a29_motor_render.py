#!/usr/bin/env python3
"""a29_motor_render.py - Motor de render COMPARTIDO (editor + agentes YouTube).

Una sola fuente de verdad para renderizar, para que el editor interactivo
(a28), el agente de Shorts y el de videos largos produzcan con la MISMA
calidad (motor original Remotion/WebGL 1080p, no slides):

  render_main()  Remotion fractal 1080p45s (o preview 720p15s)
  render_hook()  Hook vertical A10 (texto gancho, movimiento cinematografico)
  generar_voz()  Locucion neural Edge TTS (voz propia consistente, ES/EN)
  generar_srt()  Subtitulos SRT desde el guion (timestamps proporcionales)
  mux_voz()      Mezcla voz sobre musica/video (loop si la voz es mas larga)
  quemar_subs()  Subtitulos quemados con ffmpeg/libass
  sin_audio()    Version sin musica (solo voz o muda)

Fail-soft: si no hay Remotion instalado (p.ej. GitHub Actions), devuelve
None y el llamador usa su pipeline clasico. Sin shell=True.
  python a29_motor_render.py --test
Creada en E47. Costo USD 0.
"""
import argparse
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys

VERSION = "1.0.0"
HERE = os.path.dirname(os.path.abspath(__file__))

VOCES = {
    "es_f": "es-ES-ElviraNeural",
    "es_m": "es-ES-AlvaroNeural",
    "en_f": "en-US-AriaNeural",
    "en_m": "en-US-GuyNeural",
    "pt_f": "pt-BR-FranciscaNeural",
    "pt_m": "pt-BR-AntonioNeural",
}
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"
NPX = shutil.which("npx") or "npx.cmd"


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def _run(cmd, cwd=None, timeout=600):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       timeout=timeout, errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _ok(p, minimo=10000):
    return os.path.isfile(p) and os.path.getsize(p) > minimo


def root_fractal(preferida=None):
    """Raiz del proyecto fractal-film (donde vive Remotion)."""
    if preferida and os.path.isdir(os.path.join(preferida, "src")):
        return preferida
    env = os.environ.get("FRACTAL_FILM_ROOT", "")
    cands = [env,
             os.path.dirname(os.path.dirname(HERE)),          # tools->agente_v2->fractal
             os.path.join(os.path.dirname(HERE), "fractal-film"),
             r"C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film"]
    for c in cands:
        if c and os.path.isdir(os.path.join(c, "src")) \
                and os.path.isdir(os.path.join(c, "node_modules", "@remotion")):
            return c
    return None


def render_main(disponible_root, out_mp4, preview=False):
    """Render Remotion Main. preview=True: 720p 15s (frames 0-449).
    Devuelve True/False. root=None -> False (fail-soft)."""
    root = root_fractal(disponible_root)
    if not root:
        return False
    cmd = [NPX, "remotion", "render", "src/index.ts", "Main", out_mp4, "--log=error"]
    if preview:
        cmd += ["--scale=0.5", "--frames=0-449"]
    rc, log = _run(cmd, cwd=root, timeout=1800 if preview else 3600)
    if rc != 0 or not _ok(out_mp4):
        raise RuntimeError("remotion render exit=%s: %s" % (rc, log[-300:]))
    return True


def render_short(disponible_root, out_mp4, desde=0, segundos=15):
    """Render Remotion SHORT VERTICAL 1080x1920 (motor WebGL original).

    Antes el preset 'short_voz' usaba render_hook() (a10_hook_builder: texto +
    zoompan en ffmpeg) -> video "basico". Ahora usa la composicion `Short`,
    que corre el MISMO raymarch fractal que Main, solo que en vertical.

    desde   : frame del tramo de la pelicula (0 apertura; 300/630/960 morfos).
    segundos: duracion del tramo (30 fps).
    Devuelve True. root=None -> False (fail-soft, igual que render_main)."""
    root = root_fractal(disponible_root)
    if not root:
        return False
    total = 1350  # pelicula: 45 s @ 30 fps (src/timeline.ts)
    f0 = max(0, min(int(desde), total - 1))
    n = max(1, int(round(float(segundos) * 30)))
    f1 = min(total - 1, f0 + n - 1)
    cmd = [NPX, "remotion", "render", "src/index.ts", "Short", out_mp4,
           "--log=error", "--frames=%d-%d" % (f0, f1)]
    rc, log = _run(cmd, cwd=root, timeout=3600)
    if rc != 0 or not _ok(out_mp4):
        raise RuntimeError("remotion Short exit=%s: %s" % (rc, log[-300:]))
    return True


def render_hook(texto, preset_visual, segundos, out_mp4, imagen=""):
    a10 = os.path.join(HERE, "a10_hook_builder.py")
    if not os.path.isfile(a10):  # copia en repo del agente de YouTube
        a10 = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "a10_hook_builder.py")
    cmd = [sys.executable, a10, "--texto", texto or "TU NEGOCIO AQUI",
           "--preset", preset_visual, "--segundos", str(segundos),
           "--out", out_mp4]
    if imagen:
        cmd += ["--imagen", imagen]
    rc, log = _run(cmd, timeout=600)
    if rc != 0 or not _ok(out_mp4):
        raise RuntimeError("hook A10 exit=%s: %s" % (rc, log[-300:]))
    return True


def generar_voz(texto, out_mp3, voz_key="es_f"):
    voz = VOCES.get(voz_key, VOCES["es_f"])
    async def _g():
        import edge_tts
        await edge_tts.Communicate(texto, voz).save(out_mp3)
    asyncio.new_event_loop().run_until_complete(_g())
    if not _ok(out_mp3, 1000):
        raise RuntimeError("TTS no genero audio valido")
    return out_mp3


def preparar_base_archivo(archivo, segundos, out_mp4):
    """Usa un archivo adjunto del usuario (imagen o video) como base de video.
    - Imagen: la convierte a clip vertical con movimiento (hook A10 sin texto).
    - Video: lo recorta a 'segundos' y escala a 1080x1920.
    Devuelve la ruta del video base listo para mux de voz/subs."""
    ext = os.path.splitext(archivo)[1].lower()
    es_video = ext in (".mp4", ".mov", ".mkv", ".webm", ".avi")
    if es_video:
        # recortar y escalar a vertical 1080x1920, rellenar si no es vertical
        vf = ("scale=w=1080:h=1920:force_original_aspect_ratio=decrease,"
              "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,fps=30,format=yuv420p")
        cmd = [FFMPEG, "-y", "-t", str(segundos), "-i", archivo,
               "-vf", vf, "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "20", "-an", out_mp4]
        rc, log = _run(cmd, timeout=600)
        if rc != 0 or not _ok(out_mp4):
            raise RuntimeError("base video exit=%s: %s" % (rc, log[-300:]))
        return out_mp4
    # Imagen: convertir a video base con zoom suave (sin texto, solo la imagen)
    tmp_png = out_mp4 + ".base.png"
    from PIL import Image, ImageDraw
    im = Image.open(archivo).convert("RGB")
    w, h = im.size
    tw = int(h * 9 / 16)
    if tw <= w:
        im = im.crop(((w - tw) // 2, 0, (w + tw) // 2, h))
    else:
        th = int(w * 16 / 9)
        im = im.crop((0, (h - th) // 2, w, (h + th) // 2))
    im = im.resize((1080, 1920))
    im.save(tmp_png)
    frames = int(segundos * 30)
    vf = ("zoompan=z='1+0.0008*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,"
          "fade=t=in:st=0:d=0.4,fade=t=out:st=%.2f:d=0.4,vignette=angle=PI/5,format=yuv420p" % (segundos - 0.4))
    cmd = [FFMPEG, "-y", "-loop", "1", "-i", tmp_png,
           "-vf", vf, "-t", str(segundos), "-r", "30",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", out_mp4]
    rc, log = _run(cmd, timeout=600)
    if rc != 0 or not _ok(out_mp4):
        raise RuntimeError("base imagen exit=%s: %s" % (rc, log[-300:]))
    return out_mp4


def duracion(path):
    try:
        rc, out = _run([FFPROBE, "-v", "error", "-show_entries",
                        "format=duration", "-of", "json", path], timeout=60)
        return float(json.loads(out)["format"]["duration"])
    except Exception:
        return 0.0


def generar_srt(texto, out_srt, dur_total, tipo="quemados"):
    """Chunks de ~8 palabras con timestamps proporcionales a caracteres.
    tipo='quemados': estilo clasico blanco. tipo='destacados': estilo con
    color acento y borde grueso (estilo karaoke)."""
    # 6 palabras por chunk: con 8 daba 3 lineas en 1080x1920 y tapaba el
    # gancho central. 6 = 2 lineas maximas.
    palabras = str(texto or "").split()
    chunks, cur = [], []
    for w in palabras:
        cur.append(w)
        if len(cur) >= 6:
            chunks.append(" ".join(cur)); cur = []
    if cur:
        chunks.append(" ".join(cur))
    if not chunks:
        chunks = [str(texto or "")]
    total_chars = sum(len(c) for c in chunks) or 1
    def ts(s):
        s = max(0.0, s)
        h, rem = divmod(s, 3600); m, sec = divmod(rem, 60)
        return "%02d:%02d:%06.3f" % (h, m, sec)
    # SRT PURO. OJO: antes se anteponian cabeceras ASS ([V4 Styles]/[Events]);
    # libass detectaba ASS y no encontraba eventos -> los subtitulos NO se
    # dibujaban (exit 0 en silencio). Ademas un .srt con cabeceras ASS no
    # lo acepta YouTube. El estilo se aplica aparte en quemar_subs(force_style).
    t, lines = 0.0, []
    for i, c in enumerate(chunks, 1):
        seg = dur_total * len(c) / total_chars
        lines.append("%d\n%s --> %s\n%s\n" % (i, ts(t), ts(t + seg), c))
        t += seg
    with open(out_srt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return out_srt


def _tiene_audio(path):
    try:
        rc, out = _run([FFPROBE, "-v", "error", "-select_streams", "a",
                        "-show_entries", "stream=codec_type",
                        "-of", "csv=p=0", path], timeout=60)
        return rc == 0 and "audio" in out
    except Exception:
        return False


def mux_voz(video_in, voz_mp3, out_mp4, musica_baja=True, loop_video=True,
            musica_tipo="original", ducking=True):
    """Voz sobre el video. musica_baja=True mezcla la musica del video bajo
    la voz; False deja solo la voz. musica_tipo ajusta el volumen de fondo:
    original=0.22, suave=0.15, energetica=0.30, corporativa=0.18.
    ducking=True (E52, nivel lujo): la musica baja AUTOMATICAMENTE cuando
    habla la voz (sidechaincompress, como en publicidad real). Si la voz se
    corta, la musica vuelve sola.
    Si la voz dura mas que el video, el video se repite en loop."""
    dv = duracion(video_in)
    da = duracion(voz_mp3)
    vol_map = {"original": 0.22, "suave": 0.15, "energetica": 0.30,
               "corporativa": 0.18, "sin_musica": 0.0}
    bg_vol = vol_map.get(musica_tipo, 0.22)
    if musica_baja and not _tiene_audio(video_in):
        musica_baja = False  # video sin musica (p.ej. hook A10): solo voz
    cmd = [FFMPEG, "-y"]
    if loop_video and da > dv > 0:
        cmd += ["-stream_loop", "-1"]
    cmd += ["-i", video_in, "-i", voz_mp3,
            "-map", "0:v:0", "-c:v", "copy"]
    if musica_baja and ducking:
        # Ducking pro: la voz comprime la musica (threshold 0.05 ~ -26dB,
        # ratio 6, ataque 20ms, release 250ms). amix al final re-une.
        cmd += ["-filter_complex",
                "[0:a]volume=%.2f[bg];[1:a]volume=1.0,asplit=2[vo][sc];"
                "[bg][sc]sidechaincompress=threshold=0.05:ratio=6:"
                "attack=20:release=250[duck];"
                "[duck][vo]amix=inputs=2:duration=first:normalize=0[a]"
                % bg_vol,
                "-map", "[a]", "-c:a", "aac", "-b:a", "128k", "-shortest"]
    elif musica_baja:
        cmd += ["-filter_complex",
                "[0:a]volume=%.2f[bg];[1:a]volume=1.0[vo];"
                "[bg][vo]amix=inputs=2:duration=first:normalize=0[a]" % bg_vol,
                "-map", "[a]", "-c:a", "aac", "-b:a", "128k", "-shortest"]
    else:
        cmd += ["-map", "1:a:0", "-c:a", "aac", "-b:a", "128k", "-shortest"]
    if loop_video and da > dv > 0:
        cmd += ["-t", "%.2f" % da]
    cmd += [out_mp4]
    rc, log = _run(cmd, timeout=900)
    if rc != 0 or not _ok(out_mp4):
        raise RuntimeError("mux voz exit=%s: %s" % (rc, log[-300:]))
    return out_mp4


def quemar_subs(video_in, srt_path, out_mp4, tipo="quemados"):
    """Quema subtitulos SRT (libass).
    tipo='quemados': estilo clasico blanco. tipo='destacados': color acento."""
    base = os.path.basename(srt_path)
    if tipo == "destacados":
        # ASS usa &HAABBGGRR. Amarillo = &H0000FFFF (antes &H00FFFF00 = cian).
        # Fontsize en escala libass SRT (PlayRes 384x288). 40 salia gigante;
        # 16 medido visualmente = legible en 1080x1920 (ver fs16.png).
        vf = ("subtitles='%s':force_style='Fontsize=16,Bold=1,PrimaryColour=&H0000FFFF,"
              "OutlineColour=&H00000000,Outline=3,Shadow=1,MarginV=40'" % base.replace("'", ""))
    else:
        vf = "subtitles='%s'" % base.replace("'", "")
    cmd = [FFMPEG, "-y", "-i", os.path.abspath(video_in),
           "-vf", vf,
           "-c:a", "copy", os.path.abspath(out_mp4)]
    rc, log = _run(cmd, cwd=os.path.dirname(os.path.abspath(srt_path)),
                   timeout=900)
    if rc != 0 or not _ok(out_mp4):
        raise RuntimeError("quema subs exit=%s: %s" % (rc, log[-300:]))
    return out_mp4


def sin_audio(video_in, out_mp4):
    rc, log = _run([FFMPEG, "-y", "-i", video_in, "-an", "-c:v", "copy",
                    out_mp4], timeout=600)
    if rc != 0 or not _ok(out_mp4):
        raise RuntimeError("sin_audio exit=%s: %s" % (rc, log[-200:]))
    return out_mp4


# ---------------------------------------------------------------- FACULTADES
# Estilo Higgsfield (gratuito, 100% ffmpeg sobre nuestro motor WebGL):
#   camara   : transformaciones de camara multi-eje (push/pull/pan/tilt/punch)
#   rampa    : speed ramp (lento->rapido, inverso) SOLO sin voz (cambia duracion)
#   grado    : color grades / looks cinematicos (LUTs libres simuladas)
#   textura  : grano + viñeta + halacion (acabado cinematografico)
# Nada de esto es IA de pago: son filtros FFmpeg, costo USD 0.
GRADOS = {
    "natural": "",
    "cine": "colorbalance=rs=-0.08:bs=0.12:rm=-0.04:bm=0.06,"
            "eq=contrast=1.12:saturation=1.05",
    "calido": "colorbalance=rs=0.10:rm=0.06:bs=-0.06,eq=contrast=1.08:saturation=1.08",
    "frio": "colorbalance=rs=-0.10:bs=0.10,eq=contrast=1.08:saturation=0.95",
    "noir": "hue=s=0,eq=contrast=1.35:brightness=-0.03",
    "vibrante": "eq=saturation=1.45:contrast=1.12",
    "vintage": "curves=master='0/0.06 0.5/0.48 1/0.9',"
               "colorbalance=rs=0.06:bs=-0.08,eq=saturation=0.85",
    # --- NIVEL LUJO (E52: estetica publicidad Ferrari/Lamborghini/Rolex) ---
    # oro: hora dorada premium - altas luces calidas, sombras suaves
    "oro": "colorbalance=rs=0.09:rm=0.05:bs=-0.07:bm=-0.03,"
           "curves=master='0/0.02 0.5/0.50 1/0.97',"
           "eq=contrast=1.10:saturation=1.12",
    # platino: frio desaturado con negros profundos (relojes/joyas)
    "platino": "curves=master='0/0 0.5/0.44 1/0.90',"
               "colorbalance=rs=-0.06:bs=0.09,"
               "eq=contrast=1.16:saturation=0.72",
    # teal_orange: blockbuster (sombras teal, piel naranja)
    "teal_orange": "colorbalance=bs=0.14:bm=0.05:rs=0.08:rm=0.04,"
                   "eq=contrast=1.15:saturation=1.18",
    # lujo: negros aplastados + altas luces doradas + medios desaturados
    # (el look Rolex/Lamborghini de catalogo)
    "lujo": "curves=r='0/0 0.4/0.36 0.75/0.78 1/1.0':b='0/0 0.4/0.40 1/0.96',"
            "eq=contrast=1.18:saturation=0.95,"
            "colorbalance=rs=0.05:bs=-0.05:bm=-0.04",
}
CAMARAS = ("nada", "push", "pull", "pan_der", "pan_izq", "subir", "bajar",
           "zoom_punch")
RAMPAS = ("nada", "suave", "fuerte", "inversa")
TEXTURAS = ("nada", "suave", "fuerte", "halacion")
# E52: marcos cinematicos (no tocan duracion ni audio)
MARCOS = ("nada", "letterbox", "bars_suaves")


def _marco_filtros(marco, w, h):
    """Barras de cine: letterbox = ventana 16:9 centrada; bars_suaves =
    barras finas (8% de la altura) estilo reel de lujo."""
    if marco == "letterbox":
        contenido = int(round(w * 9.0 / 16.0))
        barra = max(2, (h - contenido) // 2)
    elif marco == "bars_suaves":
        barra = max(2, int(h * 0.08))
    else:
        return []
    return ["drawbox=x=0:y=0:w=%d:h=%d:color=black:t=fill" % (w, barra),
            "drawbox=x=0:y=%d:w=%d:h=%d:color=black:t=fill"
            % (h - barra, w, barra)]


def _res(path):
    """(ancho, alto) del video via ffprobe; fallback 1080x1920."""
    try:
        rc, log = _run([FFPROBE, "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", path], timeout=60)
        w, h = [int(x) for x in log.strip().split(",")[:2]]
        return w, h
    except Exception:
        return 1080, 1920


def _camara_filtros(camara, dur, w, h):
    """Filtros de movimiento de camara (expresiones por-frame, sin jitter).

    Nota: crop NO admite `t` en esta version de ffmpeg, se usa n/30.0
    (n = numero de frame a 30 fps, que es el fps del motor).
    """
    D = max(float(dur), 1.0)
    T = "(n/30.0)"   # tiempo en segundos por frame
    def crop_escalado(cw, ch, x="(iw-ow)/2", y="(ih-oh)/2"):
        return ("crop=w='%s':h='%s':x='%s':y='%s',"
                "scale=%d:%d:flags=lanczos" % (cw, ch, x, y, w, h))
    if camara == "push":            # acercar de forma constante
        z = "1+0.40*%s/%.3f" % (T, D)
        return [crop_escalado("iw/(%s)" % z, "ih/(%s)" % z)]
    if camara == "pull":            # alejar (empieza en 1.4x, termina en 1.0x)
        z = "max(1.0\\,1.40-0.40*%s/%.3f)" % (T, D)
        return [crop_escalado("iw/(%s)" % z, "ih/(%s)" % z)]
    if camara == "pan_der":
        return [crop_escalado("iw*0.80", "ih*0.80",
                              x="(iw-ow)*(0.05+0.90*%s/%.3f)" % (T, D))]
    if camara == "pan_izq":
        return [crop_escalado("iw*0.80", "ih*0.80",
                              x="(iw-ow)*(0.95-0.90*%s/%.3f)" % (T, D))]
    if camara == "subir":
        return [crop_escalado("iw*0.80", "ih*0.80",
                              y="(ih-oh)*(0.95-0.90*%s/%.3f)" % (T, D))]
    if camara == "bajar":
        return [crop_escalado("iw*0.80", "ih*0.80",
                              y="(ih-oh)*(0.05+0.90*%s/%.3f)" % (T, D))]
    if camara == "zoom_punch":      # golpe de zoom rapido en el primer 40%
        z = "1+0.45*min(%s/(0.40*%.3f)\\,1.0)" % (T, D)
        return [crop_escalado("iw/(%s)" % z, "ih/(%s)" % z)]
    return []


def _rampa_filtros(rampa, dur):
    """Speed ramp por numero de frame (fps=30 del motor). SOLO sin voz."""
    if rampa == "nada":
        return []
    n0 = max(1, int(0.35 * float(dur) * 30))
    n1 = max(n0 + 1, int(0.70 * float(dur) * 30))
    if rampa == "suave":     # lento -> normal -> rapido
        e = "if(lt(N\\,%d)\\,1.60*PTS\\,if(lt(N\\,%d)\\,PTS\\,0.60*PTS))" % (n0, n1)
    elif rampa == "fuerte":  # muy lento -> normal -> muy rapido
        e = "if(lt(N\\,%d)\\,2.20*PTS\\,if(lt(N\\,%d)\\,PTS\\,0.45*PTS))" % (n0, n1)
    elif rampa == "inversa": # rapido -> normal -> lento (remate dramatico)
        e = "if(lt(N\\,%d)\\,0.55*PTS\\,if(lt(N\\,%d)\\,PTS\\,1.70*PTS))" % (n0, n1)
    else:
        return []
    return ["setpts=%s" % e, "fps=30"]


def aplicar_facultades(video_in, out_mp4, camara="nada", rampa="nada",
                       grado="natural", textura="nada", con_voz=False,
                       marco="nada"):
    """Aplica las facultades estilo Higgsfield sobre un video ya renderizado.

    Orden: camara -> rampa -> grado de color -> textura (grano/viñeta/halacion)
    -> marco (barras de cine).
    Si hay VOZ y se pide rampa, la rampa se IGNORA (cambia la duracion y
    desfasaria la voz). Las demas facultades no tocan la duracion.
    Devuelve out_mp4. Si todo esta en 'nada' copia el archivo tal cual.
    """
    marco = marco if marco in MARCOS else "nada"
    activo = (camara != "nada" or (rampa != "nada" and not con_voz)
              or grado != "natural" or textura != "nada" or marco != "nada")
    if not activo:
        if os.path.abspath(video_in) != os.path.abspath(out_mp4):
            shutil.copy(video_in, out_mp4)
        return out_mp4
    dur = duracion(video_in)
    w, h = _res(video_in)
    vf = []
    vf += _camara_filtros(camara, dur, w, h)
    if con_voz and rampa != "nada":
        rampa = "nada"  # desfasaria la voz: se documenta y se ignora
    vf += _rampa_filtros(rampa, dur)
    if grado in GRADOS and GRADOS[grado]:
        vf.append(GRADOS[grado])
    vf += _marco_filtros(marco, w, h)
    tex = textura if textura in TEXTURAS else "nada"
    if tex == "suave":
        vf += ["noise=alls=6:allf=t", "vignette=PI/5.5"]
    elif tex == "fuerte":
        vf += ["noise=alls=14:allf=t+u", "vignette=PI/4.5"]
    # Audio: si la rampa cambio la duracion, el audio quedaria desfasado ->
    # se descarta (-an) y mux_voz lo agregara despues. Si no hay rampa, se
    # conserva la musica propia del video con -c:a copy.
    audio = ["-an"] if rampa != "nada" else ["-c:a", "copy"]
    if tex == "halacion":
        # halacion real: brillo que se derrama (screen de la propia imagen
        # desenfocada) + grano suave + viñeta
        pre = ",".join(vf) if vf else "null"
        fc = ("[0:v]%s,split[a][b];[b]gblur=sigma=10[bl];"
              "[a][bl]blend=all_mode=screen:all_opacity=0.22,"
              "noise=alls=7:allf=t,vignette=PI/5.2[v]" % pre)
        rc, log = _run([FFMPEG, "-y", "-i", video_in, "-filter_complex", fc,
                        "-map", "[v]"] + audio + ["-r", "30", "-c:v", "libx264",
                        "-preset", "veryfast", "-crf", "18", "-pix_fmt",
                        "yuv420p", out_mp4], timeout=1800)
        if rc != 0 or not _ok(out_mp4):
            raise RuntimeError("facultades(halacion) exit=%s: %s"
                               % (rc, log[-300:]))
        return out_mp4
    if not vf:
        if os.path.abspath(video_in) != os.path.abspath(out_mp4):
            shutil.copy(video_in, out_mp4)
        return out_mp4
    cmd = [FFMPEG, "-y", "-i", video_in, "-vf", ",".join(vf)] + audio + [
           "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", out_mp4]
    rc, log = _run(cmd, timeout=1800)
    if rc != 0 or not _ok(out_mp4):
        raise RuntimeError("facultades exit=%s: %s" % (rc, log[-300:]))
    return out_mp4


def selftest(base=None):
    import tempfile
    root = root_fractal(base)
    assert root, "fractal-film/Remotion no encontrado"
    d = tempfile.mkdtemp(prefix="a29_")
    voz = os.path.join(d, "voz.mp3")
    generar_voz("Prueba del motor compartido. Voz neural propia, gratis.",
                voz, "es_f")
    srt = generar_srt("Prueba del motor compartido. Voz neural propia, gratis.",
                      os.path.join(d, "subs.srt"), duracion(voz), tipo="quemados")
    assert os.path.getsize(srt) > 20
    vid = os.path.join(d, "base.mp4")
    render_main(root, vid, preview=True)
    out = os.path.join(d, "final.mp4")
    mux_voz(vid, voz, out, musica_baja=True)
    out2 = os.path.join(d, "final_subs.mp4")
    quemar_subs(out, srt, out2, tipo="quemados")
    assert _ok(out2)
    print(safe("TEST OK a29: voz+srt+remotion preview+mux+subs quemados (%d bytes)"
               % os.path.getsize(out2)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    return selftest() if a.test else 0


if __name__ == "__main__":
    sys.exit(main())
