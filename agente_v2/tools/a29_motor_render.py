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


def guardia_disco(min_gb=5.0, path=None):
    """E66 (aprobado usuario 2026-12-22): guardia de espacio en disco antes de
    renders largos. Lanza RuntimeError si el libre es < min_gb (evita renders
    que mueren a mitad y dejan archivos corruptos, leccion E36: temp 69GB).
    Devuelve GB libres."""
    destino = path or os.path.expanduser("~")
    libre_gb = shutil.disk_usage(destino).free / (1024 ** 3)
    if libre_gb < min_gb:
        raise RuntimeError(
            "guardia_disco: solo %.2f GB libres en %s (minimo %.1f GB). "
            "Liberar espacio antes de renderizar." % (libre_gb, destino, min_gb))
    return libre_gb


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
    guardia_disco()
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
    guardia_disco()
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


# --- Kokoro TTS (E70.1: ruta comercial, Apache-2.0, local sin internet) -----
KOKORO_VOICES = {
    "es_f": ("ef_dora", "es"),
    "es_m": ("em_alex", "es"),
    "en_f": ("af_heart", "en-us"),
    "en_m": ("am_adam", "en-us"),
    "pt_f": ("pf_dora", "pt-br"),
    "pt_m": ("pm_alex", "pt-br"),
}
_KOKORO_DIR = os.path.abspath(os.path.join(
    HERE, os.pardir, os.pardir, "out", "e70_1_kokoro", "models"))
_KOKORO_CACHE = {"tok": None, "sess": None, "styles": {}}


def _kokoro_sintetizar(texto, out_path, voz_key="es_f"):
    """Sintetiza voz con Kokoro ONNX (modelo local, sin internet, Apache-2.0).

    Ruta comercial preferida (docs/E70_1_derechos_voz.md): Edge TTS NO apto
    comercial. Devuelve True si genero out_path; cualquier fallo devuelve
    False (fail-soft) para caer a Edge TTS -> sintetico -> silencio.
    Requiere out/e70_1_kokoro/models/{onnx_model_fp16.onnx, voices_<v>.bin}.
    """
    try:
        import numpy as np
        import wave as _wave
        from kokoro_onnx.tokenizer import Tokenizer
        from onnxruntime import InferenceSession
    except Exception:
        return False
    try:
        vfile, lang = KOKORO_VOICES.get(voz_key, KOKORO_VOICES["es_f"])
        model = os.path.join(_KOKORO_DIR, "onnx_model_fp16.onnx")
        vbin = os.path.join(_KOKORO_DIR, "voices_%s.bin" % vfile)
        if not (os.path.isfile(model) and os.path.isfile(vbin)):
            return False
        if _KOKORO_CACHE["tok"] is None:
            _KOKORO_CACHE["tok"] = Tokenizer()
            _KOKORO_CACHE["sess"] = InferenceSession(model)
        tok, sess = _KOKORO_CACHE["tok"], _KOKORO_CACHE["sess"]
        if vfile not in _KOKORO_CACHE["styles"]:
            _KOKORO_CACHE["styles"][vfile] = np.fromfile(
                vbin, dtype=np.float32).reshape(-1, 1, 256)
        # Kokoro produce NaN para textos largos (>~100 tokens). Solucion:
        # dividir en chunks por oraciones/palabras, sintetizar cada uno y
        # concatenar los arrays de audio. Max 80 tokens por chunk (margen).
        MAX_TOKENS = 80
        style_all = _KOKORO_CACHE["styles"][vfile]

        # Dividir texto en chunks por oraciones primero, luego por palabras
        import re as _re
        oraciones = _re.split(r'(?<=[.!?])\s+', texto.strip())
        chunks_texto = []
        for o in oraciones:
            o = o.strip()
            if not o:
                continue
            # Si una oracion es muy larga, dividir por palabras
            palabras = o.split()
            cur = []
            for w in palabras:
                cur.append(w)
                # estimar tokens: ~1.2 tokens por palabra promedio
                if len(cur) >= 12:
                    chunks_texto.append(" ".join(cur))
                    cur = []
            if cur:
                chunks_texto.append(" ".join(cur))
        if not chunks_texto:
            chunks_texto = [texto]

        # Sintetizar cada chunk por separado. Guardia de contenido: si un chunk
        # devuelve NaN o silencio (Kokoro falla con algunas filas de estilo),
        # se reintenta con otra fila de estilo y mas fino; solo si sigue sin
        # contenido se descarta el chunk (nunca se cuela silencio en la voz).
        def _chunk_con_contenido(audio):
            if audio is None or len(audio) == 0:
                return False
            if np.issubdtype(audio.dtype, np.floating):
                if float(np.mean(np.isnan(audio))) > 0.02:
                    return False
            finito = np.where(np.isnan(audio) | np.isinf(audio), 0.0, audio)
            rms = (float(np.sqrt(np.mean(np.square(finito))))
                   if len(finito) else 0.0)
            return rms > 0.004

        def _sintetizar_chunk(chunk_texto, lang, style_all):
            phon = None
            for l in (lang, "en-us"):
                try:
                    phon = tok.phonemize(chunk_texto, lang=l)
                    break
                except Exception:
                    continue
            if not phon:
                return None
            tokens = tok.tokenize(phon)
            if not tokens or len(tokens) > 500:
                return None
            # Si aun es muy largo, truncar a MAX_TOKENS
            if len(tokens) > MAX_TOKENS:
                tokens = tokens[:MAX_TOKENS]
            n_estilos = style_all.shape[0]
            base = min(len(tokens), n_estilos - 1)
            candidatos = []
            for idx in (base, 0, n_estilos // 2, 1, n_estilos - 1):
                if idx not in candidatos:
                    candidatos.append(idx)
            for idx in candidatos:
                ref_s = style_all[idx]
                ids = np.array([[0] + list(tokens) + [0]], dtype=np.int64)
                audio = sess.run(None, {
                    "input_ids": ids,
                    "style": ref_s,
                    "speed": np.ones(1, dtype=np.float32),
                })[0][0]
                if _chunk_con_contenido(audio):
                    return np.nan_to_num(audio, nan=0.0, posinf=1.0,
                                         neginf=-1.0)
            # Reintento mas fino: partir el chunk a la mitad
            palabras = chunk_texto.split()
            if len(palabras) >= 2:
                medio = len(palabras) // 2
                a = _sintetizar_chunk(" ".join(palabras[:medio]), lang,
                                     style_all)
                b = _sintetizar_chunk(" ".join(palabras[medio:]), lang,
                                     style_all)
                if a is not None and b is not None:
                    return np.concatenate([a, b])
            return None

        chunks_fallos = []
        audio_parts = []
        for chunk in chunks_texto:
            chunk = chunk.strip()
            if not chunk:
                continue
            audio = _sintetizar_chunk(chunk, lang, style_all)
            if audio is None:
                chunks_fallos.append(chunk[:60])
                continue
            audio_parts.append(audio)

        if chunks_fallos:
            print("AVISO Kokoro: %d chunk(s) sin contenido tras reintentos: %s"
                  % (len(chunks_fallos), chunks_fallos[:3]))
        if not audio_parts:
            return False
        audio = np.concatenate(audio_parts)
        tmp_wav = out_path + ".kokoro.wav"
        data = (np.clip(audio, -1.0, 1.0) * 32767.0).astype("<i2")
        with _wave.open(tmp_wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(24000)
            w.writeframes(data.tobytes())
        # convertir al formato/extension que esperan los llamadores (voz.mp3)
        rc, _ = _run([FFMPEG, "-y", "-i", tmp_wav, "-ar", "44100",
                      "-c:a", "libmp3lame", out_path], timeout=180)
        try:
            os.remove(tmp_wav)
        except Exception:
            pass
        return rc == 0 and _ok(out_path, 1000)
    except Exception:
        return False


# E70.1: fuente de la ultima voz generada (a38 la registra en resumen_run.json).
# Valores: "kokoro" (Apache-2.0, apto comercial) | "edge_tts" (NO apto comercial)
# | "sintetico_ffmpeg" | "silencio" | None (aun no se genero).
ULTIMA_VOZ_FUENTE = None

# E70.1b (ChatGPT 2026-12-22): fuentes SIN derechos de terceros, aptas para
# produccion comercial. El gate de publicacion (a37) usa esta lista.
# Edge TTS NO esta aqui (ver docs/E70_1_derechos_voz.md): dictamen del
# proyecto = NO apto comercial sin autorizacion documentada de Microsoft.
VOZ_AUTORIZADA_COMERCIAL = ("kokoro", "sintetico_ffmpeg",
                            "sintetico_ffmpeg_fallback", "silencio")


def generar_voz(texto, out_mp3, voz_key="es_f", modo_comercial=True):
    """Genera voz neural. Cadena comercial (E70.1b, modo_comercial=True):
    Kokoro (local, Apache-2.0) -> sintetico ffmpeg -> silencio.
    Edge TTS queda DESHABILITADO en produccion comercial: solo se usa con
    modo_comercial=False (uso interno/dev con autorizacion explicita).
    Nunca se queda sin audio. La fuente usada queda en ULTIMA_VOZ_FUENTE."""
    global ULTIMA_VOZ_FUENTE
    # 1) Kokoro: local, sin internet, apto comercial. Preferido desde E70.1.
    if _kokoro_sintetizar(texto, out_mp3, voz_key):
        ULTIMA_VOZ_FUENTE = "kokoro"
        return out_mp3

    # 2) Edge TTS SOLO si no es modo comercial (E70.1b: deshabilitado en
    # produccion; requiere internet y ver docs/E70_1_derechos_voz.md)
    if not modo_comercial:
        try:
            voz = VOCES.get(voz_key, VOCES["es_f"])
            async def _g():
                import edge_tts
                await edge_tts.Communicate(texto, voz).save(out_mp3)
            asyncio.new_event_loop().run_until_complete(_g())
            if _ok(out_mp3, 1000):
                ULTIMA_VOZ_FUENTE = "edge_tts"
                return out_mp3
        except Exception:
            pass  # caerá al fallback sintético abajo
    # En modo comercial: Edge se salta (fuente no autorizada) y se cae al
    # sintetico autorizado de abajo.

    # Fallback: audio sintético con ffmpeg (siempre funciona, sin internet)
    try:
        dur = max(3.0, len(texto) * 0.08)  # ~0.08s por caracter
        # E70.1b fix: pcm_s16le NO se puede muxear en contenedor .mp3 (rc!=0
        # y el fallback caia siempre a silencio). Ahora se usa el codec por
        # defecto del contenedor .mp3 (libmp3lame).
        rc, log = _run([
            FFMPEG, "-y",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=%.2f" % dur,
            "-ar", "44100", "-ac", "1",
            "-t", "%.2f" % dur, out_mp3
        ], timeout=120)
        if rc == 0 and _ok(out_mp3, 1000):
            ULTIMA_VOZ_FUENTE = "sintetico_ffmpeg"
            return out_mp3
    except Exception:
        pass

    # Último recurso: audio de silencio
    try:
        dur = max(3.0, len(texto) * 0.08)
        rc, log = _run([
            FFMPEG, "-y",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
            "-t", "%.2f" % dur, out_mp3
        ], timeout=60)
        if rc == 0 and _ok(out_mp3, 1000):
            ULTIMA_VOZ_FUENTE = "silencio"
            return out_mp3
    except Exception:
        pass

    ULTIMA_VOZ_FUENTE = None
    raise RuntimeError("No se pudo generar audio (Kokoro/sintetico/ffmpeg) en modo comercial")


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


# ---------------------------------------------------------------- B-ROLL REAL
# Fuente de footage gratis para competir con videos reales del agente Shorts.
# Orden de preferencia (costo USD 0):
#   1. Pollinations (sin API key, gratis, imagen/video por palabra clave)
#   2. Pexels / Unsplash (API key gratis opcional, en .env si el usuario la tiene)
BROLL_FUENTES = ("pollinations", "pexels", "unsplash")


def _http_get(url, timeout=60):
    """GET simple con urllib (stdlib), sin dependencias externas."""
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def descargar_broll(termino, out_mp4, segundos, fuente_pref=None):
    """Descarga footage real gratis por palabra clave y lo prepara como base
    vertical 1080x1920 de 'segundos' duracion.

    Orden:
      1. Pollinations (sin key): https://image.pollinations.ai/prompt/<termino>
         o /video/<prompt> (video generado, puede tardar).
      2. Pexels (si hay PEXELS_API_KEY en .env): buscar videos gratis.
      3. Unsplash (si hay UNSPLASH_ACCESS_KEY en .env): buscar fotos gratis.

    Si no se puede descargar (sin internet, sin key, fuente caida),
    devuelve None y el llamador usa su pipeline normal (Remotion/archivo local).
    Costo USD 0."""
    termino_s = termino.replace(" ", "%20")
    intentos = []

    # 1) Pollinations - imagen (siempre disponible, sin key)
    intentos.append(("pollinations_imagen",
        "https://image.pollinations.ai/prompt/%s?width=1080&height=1920&nologo=true" % termino_s))

    # 2) Pollinations - video (generado por IA, puede tardar, sin key)
    intentos.append(("pollinations_video",
        "https://video.pollinations.ai/prompt/%s?nologo=true" % termino_s))

    # 3) Pexels (necesita key)
    pex_key = os.environ.get("PEXELS_API_KEY", "")
    if pex_key:
        intentos.append(("pexels",
            "https://api.pexels.com/v1/videos/search?query=%s&per_page=1&orientation=portrait" % termino_s))

    # 4) Unsplash (necesita key)
    uns_key = os.environ.get("UNSPLASH_ACCESS_KEY", "")
    if uns_key:
        intentos.append(("unsplash",
            "https://api.unsplash.com/photos/random?query=%s&orientation=portrait&w=1080&h=1920" % termino_s))

    descargado = None
    for nombre, url in intentos:
        try:
            datos = _http_get(url, timeout=45)
            if nombre == "pexels" and pex_key:
                import json as _json
                j = _json.loads(datos.decode("utf-8", "replace"))
                videos = j.get("videos", [])
                if videos:
                    # obtener el archivo de mejor calidad
                    vs = sorted(videos[0].get("video_files", []),
                                key=lambda v: v.get("width", 0), reverse=True)
                    if vs:
                        url_video = vs[0]["link"]
                        datos = _http_get(url_video, timeout=120)
                        tmp = out_mp4 + ".pexels.mp4"
                        with open(tmp, "wb") as f:
                            f.write(datos)
                        descargado = tmp
                        break
            elif nombre == "unsplash" and uns_key:
                import json as _json
                j = _json.loads(datos.decode("utf-8", "replace"))
                url_img = j.get("urls", {}).get("regular")
                if url_img:
                    datos = _http_get(url_img, timeout=60)
                    tmp = out_mp4 + ".unsplash.jpg"
                    with open(tmp, "wb") as f:
                        f.write(datos)
                    descargado = tmp
                    break
            else:
                # Pollinations: datos es directamente el archivo (imagen o video)
                ext = ".jpg" if "imagen" in nombre else ".mp4"
                tmp = out_mp4 + "." + nombre + ext
                with open(tmp, "wb") as f:
                    f.write(datos)
                if os.path.getsize(tmp) > 5000:
                    descargado = tmp
                    break
                else:
                    os.remove(tmp)
        except Exception:
            continue  # prueba la siguiente fuente

    if not descargado or not os.path.isfile(descargado):
        return None  # nada descargado: fail-soft

    # Preparar el archivo descargado como base vertical
    try:
        return preparar_base_archivo(descargado, segundos, out_mp4)
    finally:
        # limpiar temporal de descarga si es distinto del out
        if descargado != out_mp4 and os.path.isfile(descargado):
            try:
                os.remove(descargado)
            except Exception:
                pass


def broll_estado():
    """Devuelve que fuentes de broll estan disponibles (sin hacer peticiones)."""
    st = {"pollinations": True}  # siempre disponible (sin key)
    st["pexels"] = bool(os.environ.get("PEXELS_API_KEY"))
    st["unsplash"] = bool(os.environ.get("UNSPLASH_ACCESS_KEY"))
    return st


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


def _generar_sonido_sintetico(tipo, dur_s, out_wav):
    """Genera un sonido sintético (riser/hit/transicion) con ffmpeg, sin
    depender de archivos externos. Costo USD 0.
    - riser: tono que sube de frecuencia (sweep) + ruido blanco suave.
    - hit: golpe breve de ruido + tono grave.
    - transicion: riser corto + hit al final.
    Devuelve la ruta del wav generado."""
    sr = 22050
    if tipo == "riser":
        # sweep logaritmico 200Hz -> 1500Hz en dur_s, volumen -12dB
        af = ("anullsrc=r=%d:cl=mono,"
              "asetpts=N/SR/TB,"
              "apulsar=hz=200:dur=%s,"
              "volume=-12" % (sr, dur_s))
        # mejor: generador de tono con frecuencia variable via expr
        af = ("anullsrc=r=%d:cl=mono,"
              "aexpr='sin(2*PI*200*(1+(t/%s))*t)':c=1:r=%d" % (sr, dur_s, sr))
    elif tipo == "hit":
        # golpe breve: ruido + decay rápido
        af = ("anullsrc=r=%d:cl=mono,"
              "aexpr='if(lt(t,0.15),sin(2*PI*120*t)*exp(-12*t)*0.6,0)':c=1:r=%d" % (sr, sr))
    elif tipo == "transicion":
        # riser corto (0.8s) + hit al final
        af = ("anullsrc=r=%d:cl=mono,"
              "aexpr='if(lt(t,0.8),sin(2*PI*300*(1+t)*t)*exp(-2*t),"
              "if(lt(t,1.0),sin(2*PI*150*(t-0.8))*exp(-20*(t-0.8))*0.8,0))':c=1:r=%d" % (sr, sr))
    else:
        return None
    cmd = [FFMPEG, "-y", "-f", "lavfi", "-i", af,
           "-t", str(dur_s), "-c:a", "pcm_s16le", "-ar", str(sr), out_wav]
    rc, log = _run(cmd, timeout=120)
    if rc != 0 or not os.path.isfile(out_wav):
        return None
    return out_wav


def mezclar_sound_design(audio_in, tipo, dur_video, out_audio):
    """Mezcla sonido sintético (riser/hit/transicion) sobre el audio del video.
    - riser: sube al inicio y se funde (ideal para gancho).
    - hit: golpe al inicio (impacto).
    - transicion: riser + hit al inicio.
    Devuelve la ruta del audio mezclado (wav->mp3)."""
    if tipo == "nada":
        return audio_in
    wav = audio_in.rsplit(".", 1)[0] + "_sd.wav"
    sd = _generar_sonido_sintetico(tipo, min(dur_video, 3.0), wav)
    if sd is None:
        return audio_in
    # mezclar: sonido SD al inicio (0.5s) + audio original
    # dur del sd = min(dur_video,3)
    cmd = [FFMPEG, "-y",
           "-i", audio_in, "-i", sd,
           "-filter_complex",
           "[1:a]volume=0.5,afade=t=out:st=0:d=1.5[sd];"
           "[0:a][sd]amix=inputs=2:duration=first:normalize=0[a]",
           "-map", "[a]", "-c:a", "aac", "-b:a", "192k",
            "-ar", "48000", "-ac", "2", out_audio]
    rc, log = _run(cmd, timeout=180)
    if rc != 0 or not os.path.isfile(out_audio):
        return audio_in
    return out_audio


def mux_voz(video_in, voz_mp3, out_mp4, musica_baja=True, loop_video=True,
            musica_tipo="original", ducking=True, sound_design="nada",
            musica_archivo=None):
    """Voz sobre el video. musica_baja=True mezcla la musica bajo la voz;
    False deja solo la voz. musica_tipo ajusta el volumen de fondo:
    original=0.22, suave=0.15, energetica=0.30, corporativa=0.18.
    ducking=True (E52, nivel lujo): la musica baja AUTOMATICAMENTE cuando
    habla la voz (sidechaincompress, como en publicidad real).
    sound_design (E53): riser/hit/transicion sintético al inicio del audio.
    musica_archivo (fix E70.2b 2026-12-23): si el video NO trae pista de
    audio y se pasa un archivo de musica, se usa como cama (loop si es mas
    corta que el video). FIX: la VOZ ya NO se loop-ea (bug: repetia el
    gancho y cortaba a mitad de frase). La voz suena UNA vez; la cola la
    cubre la musica (o silencio limpio si no hay musica). loop_video queda
    deprecado (no-op, se acepta por compatibilidad)."""
    dv = duracion(video_in)
    da = duracion(voz_mp3)
    vol_map = {"original": 0.22, "suave": 0.15, "energetica": 0.30,
               "corporativa": 0.18, "sin_musica": 0.0}
    bg_vol = vol_map.get(musica_tipo, 0.22)

    video_trae_audio = _tiene_audio(video_in)
    # Cama de musica (fix E70.2b): la del video si la trae; si el video no
    # trae audio, musica_archivo (si existe). Si no hay ninguna, solo voz.
    usar_cama_video = bool(musica_baja and video_trae_audio)
    usar_cama_archivo = bool(musica_baja and not video_trae_audio
                             and musica_archivo and os.path.isfile(musica_archivo))
    if musica_baja and not video_trae_audio and not usar_cama_archivo:
        musica_baja = False  # sin musica disponible: solo voz (cola limpia)

    cmd = [FFMPEG, "-y", "-i", video_in]
    # FIX 2026-12-23 (E70.2b): la VOZ NUNCA se loop-ea. Antes, si la voz era
    # mas corta que el video se repetia en loop (-stream_loop -1), lo que
    # hacia que el short repitiera el gancho y cortara a mitad de frase.
    # Ahora la voz suena UNA sola vez y la cola la cubre la cama (musica).
    cmd += ["-i", voz_mp3]
    # Cama por archivo (solo si el video no trae audio): input 2. Loop solo
    # si la musica es mas corta que el video; -t dv (abajo) acota la salida.
    if usar_cama_archivo:
        d_music = duracion(musica_archivo)
        if dv > d_music > 0:
            cmd += ["-stream_loop", "-1"]
        cmd += ["-i", musica_archivo]
    cmd += ["-map", "0:v:0", "-c:v", "copy"]
    # Fuente de la cama: [0:a] (audio del video) o [2:a] (archivo).
    cama = "0:a" if usar_cama_video else ("2:a" if usar_cama_archivo else None)
    if os.environ.get("MUX_DEBUG"):
        print("MUX_DEBUG video_trae_audio=%s usar_cama_video=%s "
              "usar_cama_archivo=%s musica_archivo=%s cama=%s dv=%.2f da=%.2f"
              % (video_trae_audio, usar_cama_video, usar_cama_archivo,
                 musica_archivo, cama, dv, da), flush=True)
    # Pre-mezclar sound design sobre la voz si se pide
    voz_final = voz_mp3
    if sound_design != "nada" and voz_mp3:
        voz_sd = voz_mp3.rsplit(".", 1)[0] + "_sd.mp3"
        voz_final = mezclar_sound_design(voz_mp3, sound_design, da, voz_sd)
    if cama and ducking:
        # Ducking pro: la voz comprime la musica (threshold 0.05 ~ -26dB,
        # ratio 6, ataque 20ms, release 250ms). amix al final re-une.
        # FIX E70.2b (causa raiz medida 2026-12-23): sidechaincompress TRUNCA
        # su salida a la duracion del SIDECHAIN (la voz). Si la voz es mas
        # corta que el video, la cama de musica se cortaba con la voz y la
        # cola quedaba SIN audio (audio 24.75s en video 29s -> cobertura
        # 85.3%% FALLA). Solucion: pad-dear la voz a la duracion del video
        # (apad=whole_dur=dv) ANTES del asplit, asi el sidechain mide dv y la
        # cama musica cubre TODO el video. La cola queda sin ducking, que es
        # lo correcto: ai no hay voz no hay nada que duck-ear.
        cmd += ["-filter_complex",
                "[%s]volume=%.2f[bg];[1:a]volume=1.0,apad=whole_dur=%.2f,"
                "asplit=2[vo][sc];"
                "[bg][sc]sidechaincompress=threshold=0.05:ratio=6:"
                "attack=20:release=250[duck];"
                "[duck][vo]amix=inputs=2:duration=longest:normalize=0[a]"
                % (cama, bg_vol, dv),
                "-map", "[a]", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-ac", "2"]
    elif cama:
        cmd += ["-filter_complex",
                "[%s]volume=%.2f[bg];[1:a]volume=1.0[vo];"
                "[bg][vo]amix=inputs=2:duration=longest:normalize=0[a]"
                % (cama, bg_vol),
                "-map", "[a]", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-ac", "2"]
    else:
        cmd += ["-map", "1:a:0", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-ac", "2"]
    # Duracion de salida: siempre la del VIDEO (la base manda).
    # Si la voz es mas larga, se corta al final del video; si es mas corta
    # y loop_activo, se repite para cubrirla. NUNCA alargar el video con
    # la voz (bug 2026-12-18: salida de 32s con base de 20s).
    if dv > 0:
        cmd += ["-t", "%.2f" % dv]
    cmd += [out_mp4]
    rc, log = _run(cmd, timeout=900)
    # limpieza de wav temporal de sound design
    try:
        if sound_design != "nada":
            for suf in ("_sd.wav", "_sd.mp3"):
                p = voz_mp3.rsplit(".", 1)[0] + suf
                if os.path.isfile(p):
                    os.remove(p)
    except Exception:
        pass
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
# E53 - Color selectivo por hue (estilo Lamborghini: mantener un color, resto B/N)
COLOR_SELECTIVO = ("nada", "rojo", "azul", "verde", "amarillo", "naranja", "morado")
# E53 - Slow motion (solo sin voz, cambia duracion)
SLOWMO = ("nada", "lento", "muy_lento", "cinetico")
# E53 - Cortes al beat (cortes rítmicos, solo sin voz)
BEAT_CUT = ("nada", "rapido", "dinamico")
# E53 - Sound design (risers/hits sobre el audio)
SOUND_DESIGN = ("nada", "riser", "hit", "transicion")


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


def _color_selectivo_filtros(color):
    """Color selectivo por hue (estilo Lamborghini/publicidad de lujo).
    Mantiene solo el canal del color indicado y pone el resto en B/N.
    Usa colorchannelmixer (estable, sin expresiones complejas) + blend con B/N.
    rr/gg/bb: peso de cada canal (1.0 = mantener, 0.0-0.2 = suprimir)."""
    # colorchannelmixer: rr=rojo, gg=verde, bb=azul
    # Para mantener solo un color, suprimimos los otros dos canales (~0.15)
    # y luego mezclamos con una copia B/N para que solo quede ese color vivo.
    mixes = {
        "rojo":    "rr=1:gg=0.15:bb=0.15",   # solo rojo vivo
        "azul":    "rr=0.15:gg=0.15:bb=1",   # solo azul vivo
        "verde":   "rr=0.15:gg=1:bb=0.15",   # solo verde vivo
        "amarillo":"rr=1:gg=1:bb=0.15",      # rojo+verde = amarillo
        "naranja": "rr=1:gg=0.5:bb=0.15",    # rojo+verde parcial = naranja
        "morado":  "rr=1:gg=0.15:bb=1",      # rojo+azul = morado
    }
    mix = mixes.get(color, mixes["rojo"])
    # Filter_complex: input [0:v], output [v]
    vf = ("[0:v]split[main][mask];"
          "[mask]format=gray[maskbw];"
          "[main]colorchannelmixer=%s[main];"
          "[main][maskbw]blend=all_mode=normal:all_opacity=1[v0]" % mix)
    return [vf]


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
                       marco="nada", color_sel="nada", slowmo="nada",
                       beat_cut="nada", sound_design="nada"):
    """Aplica las facultades estilo Higgsfield sobre un video ya renderizado.

    Orden: camara -> slowmo -> beat_cut -> rampa -> grado de color ->
    color_selectivo -> textura (grano/viñeta/halacion) -> marco (barras de cine).
    Si hay VOZ y se pide rampa/slowmo/beat_cut, se IGNORA (cambian la duracion y
    desfasarian la voz). Las demas facultades no tocan la duracion.
    Sound design se aplica sobre el AUDIO (separado del video).
    Devuelve out_mp4. Si todo esta en 'nada' copia el archivo tal cual.
    """
    marco = marco if marco in MARCOS else "nada"
    color_sel = color_sel if color_sel in COLOR_SELECTIVO else "nada"
    slowmo = slowmo if slowmo in SLOWMO else "nada"
    beat_cut = beat_cut if beat_cut in BEAT_CUT else "nada"
    sound_design = sound_design if sound_design in SOUND_DESIGN else "nada"
    activo = (camara != "nada" or (rampa != "nada" and not con_voz)
              or (slowmo != "nada" and not con_voz)
              or (beat_cut != "nada" and not con_voz)
              or grado != "natural" or color_sel != "nada"
              or textura != "nada" or marco != "nada"
              or sound_design != "nada")
    if not activo:
        if os.path.abspath(video_in) != os.path.abspath(out_mp4):
            shutil.copy(video_in, out_mp4)
        return out_mp4
    dur = duracion(video_in)
    w, h = _res(video_in)
    # Separar filtros simples (para -vf unidos con ",") de complejos
    # (para -filter_complex, contienen ";" o "[").
    vf_simple = []
    vf_complex = []
    vf = []
    vf += _camara_filtros(camara, dur, w, h)
    # --- E53: slow motion ---
    if slowmo != "nada" and not con_voz:
        slow = {"lento": 0.50, "muy_lento": 0.33, "cinetico": 0.25}[slowmo]
        # setpts para ralentizar (PTS * factor > 1 = mas lento)
        vf.append("setpts=PTS*%s" % (1.0 / slow))
        # audio: se descarta (rampa/slowmo cambian duracion) -> mux_voz re-une
        audio_flag = ["-an"]
        dur = dur * (1.0 / slow)  # nueva duracion estimada
    else:
        if con_voz and slowmo != "nada":
            slowmo = "nada"  # desfasaria la voz: se documenta y se ignora
        audio_flag = None  # se decide despues
    # --- E53: cortes al beat (desactivado por simplicidad/estabilidad;
    #    requiere filter_complex con muchos segmentos)
    if beat_cut != "nada" and not con_voz:
        beat_cut = "nada"  # se ignora en esta version; usar camara/rampa en su lugar
    else:
        if con_voz and beat_cut != "nada":
            beat_cut = "nada"  # desfasaria la voz
    if con_voz and rampa != "nada":
        rampa = "nada"  # desfasaria la voz: se documenta y se ignora
    vf += _rampa_filtros(rampa, dur)
    if grado in GRADOS and GRADOS[grado]:
        vf.append(GRADOS[grado])
    # --- E53: color selectivo por hue (es filter_complex: split+blend) ---
    if color_sel != "nada":
        vf_complex.append(_color_selectivo_filtros(color_sel)[0])
    vf += _marco_filtros(marco, w, h)
    tex = textura if textura in TEXTURAS else "nada"
    if tex == "suave":
        vf += ["noise=alls=6:allf=t", "vignette=PI/5.5"]
    elif tex == "fuerte":
        vf += ["noise=alls=14:allf=t+u", "vignette=PI/4.5"]
    # Audio: si slowmo/beat_cut cambiaron la duracion, el audio quedaria
    # desfasado -> se descarta (-an) y mux_voz lo agregara despues.
    audio = audio_flag if audio_flag is not None else \
        (["-an"] if (slowmo != "nada" or beat_cut != "nada") else ["-c:a", "copy"])
    # Sound design: se aplica sobre el audio final en mux_voz (post-proceso)
    _sd_meta = {"sound_design": sound_design, "video_in": video_in}
    try:
        with open(out_mp4 + ".sd.json", "w", encoding="utf-8") as f:
            json.dump(_sd_meta, f)
    except Exception:
        pass
    # PASO A: aplicar filtros simples con -vf (si los hay) -> archivo intermedio
    trabajo = video_in
    if vf:
        inter1 = out_mp4 + ".simple.mp4"
        cmd = [FFMPEG, "-y", "-i", trabajo, "-vf", ",".join(vf)] + audio + [
               "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
               "-pix_fmt", "yuv420p", inter1]
        rc, log = _run(cmd, timeout=1800)
        if rc != 0 or not _ok(inter1):
            raise RuntimeError("facultades(simple) exit=%s: %s" % (rc, log[-300:]))
        trabajo = inter1
    # PASO B: aplicar filtros complejos con -filter_complex (si los hay)
    if vf_complex:
        # Cada complejo ya tiene su propia etiqueta de input ([0:v]) y output ([v]).
        # Unirlos: el output [v] del complejo i se conecta al input [0:v] del i+1.
        chain = vf_complex[0]  # primero ya empieza con [0:v] y termina con [v]
        for i in range(1, len(vf_complex)):
            siguiente = vf_complex[i]
            # Reemplazar [0:v] del siguiente por [v{i-1}] (output del anterior)
            siguiente = siguiente.replace("[0:v]", "[v%d]" % (i - 1))
            # Asegurar output único
            if siguiente.endswith("[v]"):
                siguiente = siguiente[:-3] + "[v%d]" % i
            chain += ";" + siguiente
        cmd = [FFMPEG, "-y", "-i", trabajo, "-filter_complex", chain,
               "-map", "[v%d]" % (len(vf_complex) - 1)] + audio + [
               "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
               "-pix_fmt", "yuv420p", out_mp4]
        rc, log = _run(cmd, timeout=1800)
        if rc != 0 or not _ok(out_mp4):
            raise RuntimeError("facultades(complex) exit=%s: %s" % (rc, log[-300:]))
    elif trabajo != out_mp4:
        # Solo filtros simples, copiar intermedio al output final
        if os.path.abspath(trabajo) != os.path.abspath(out_mp4):
            shutil.copy(trabajo, out_mp4)
    # Limpiar archivos intermedios
    try:
        if os.path.exists(out_mp4 + ".simple.mp4"):
            os.remove(out_mp4 + ".simple.mp4")
    except Exception:
        pass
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
