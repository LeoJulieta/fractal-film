#!/usr/bin/env python3
"""a28_editor_interactivo.py - Editor interactivo local (opcion A, clean-room).

Web local http://127.0.0.1:8765: elegis preset -> se renderiza -> ves el video.
Motores (todos gratis, ya verificados):
  - main1080   : Remotion 1080p completo (motor ORIGINAL fractal-film, 45s)
  - main720prev: Remotion 720p preview 15s (rapido para iterar)
  - hook_a10   : hook cinematografico A10 (texto gancho, 1080x1920, segundos)
Cola secuencial (1 render a la vez), trabajos en out/editor_jobs/<id>/.
Solo escucha en 127.0.0.1. Sin shell=True. Guardia de disco >3 GB.
  python a28_editor_interactivo.py [--puerto 8765] [--test]
Creada en E45 (opcion A del usuario). Costo USD 0.
"""
import argparse
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

VERSION = "2.0.0"
HERE = os.path.dirname(os.path.abspath(__file__))
AGENTE = os.path.dirname(HERE)
ROOT = os.path.dirname(AGENTE)
JOBS = os.path.join(ROOT, "out", "editor_jobs")
NPX = shutil.which("npx") or "npx.cmd"

# Motor compartido a29 (mismo que usan el agente de Shorts y el de largos)
import importlib.util as _ilu
_sp = _ilu.spec_from_file_location("a29_motor_render",
                                   os.path.join(HERE, "a29_motor_render.py"))
MOTOR = _ilu.module_from_spec(_sp)
_sp.loader.exec_module(MOTOR)


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def san_name(s):
    s = re.sub(r"[^A-Za-z0-9 _-]", "", str(s or "")).strip()
    return (s[:40] or "trabajo")


def job_path(jid):
    return os.path.join(JOBS, jid)


def save_job(job):
    d = job_path(job["id"])
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "job.json"), "w", encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=True, indent=1)


def load_jobs():
    out = []
    if os.path.isdir(JOBS):
        for jid in sorted(os.listdir(JOBS)):
            p = os.path.join(JOBS, jid, "job.json")
            if os.path.isfile(p):
                try:
                    out.append(json.load(open(p, encoding="utf-8")))
                except Exception:
                    pass
    return sorted(out, key=lambda j: j.get("created", ""))


def preset_cmd(preset, texto, out_mp4):
    if preset == "main1080":
        return [NPX, "remotion", "render", "src/index.ts", "Main", out_mp4, "--log=error"], 3600
    if preset == "main720prev":
        return [NPX, "remotion", "render", "src/index.ts", "Main", out_mp4,
                "--log=error", "--scale=0.5", "--frames=0-449"], 1800
    if preset == "hook_a10":
        return [sys.executable, os.path.join(AGENTE, "tools", "a10_hook_builder.py"),
                "--texto", texto or "TU NEGOCIO AQUI", "--preset", "sports",
                "--segundos", "4", "--out", out_mp4], 600
    return None, 0


Q = queue.Queue()
WORKER_ON = threading.Event()


def worker():
    while WORKER_ON.is_set():
        try:
            job = Q.get(timeout=1)
        except queue.Empty:
            continue
        run_job(job)


def run_job(job):
    d = job_path(job["id"])
    os.makedirs(d, exist_ok=True)
    out_mp4 = os.path.join(d, "video.mp4")
    job["status"] = "rendering"
    job["started"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_job(job)
    free_gb = shutil.disk_usage(ROOT).free / 1073741824
    if free_gb < 3:
        job.update(status="error", ended=time.strftime("%H:%M:%S"),
                   error="disco libre <3 GB (%.1f GB): abortado por guardia" % free_gb)
        save_job(job)
        return
    try:
        # 1) Brief del usuario: que material quiere (queda guardado y descargable)
        brief = (job.get("brief") or "").strip()
        with open(os.path.join(d, "brief.txt"), "w", encoding="utf-8") as f:
            f.write("Nombre: %s\nPreset: %s\nArchivo adjunto: %s\n\nDESCRIPCION DEL MATERIAL:\n%s\n\n"
                    "TEXTO EN PANTALLA:\n%s\n\nGUION DE VOZ:\n%s\n"
                    % (job.get("name", ""), job.get("preset", ""), job.get("archivo", ""),
                       brief, job.get("texto", ""), job.get("guion", "")))
        preset = job["preset"]
        texto = job.get("texto", "")
        guion = (job.get("guion") or brief or texto or "").strip()
        voz_mp3 = None
        voz_fuente = None
        if job.get("voz", "ninguna") != "ninguna" and guion:
            voz_mp3 = os.path.join(d, "voz.mp3")
            # E70.1b: el editor corre en modo comercial (default True) -> solo
            # Kokoro/sintetico/silencio; Edge queda deshabilitado aqui.
            MOTOR.generar_voz(guion, voz_mp3, job.get("voz", "es_f"))
            voz_fuente = MOTOR.ULTIMA_VOZ_FUENTE
            job["voz_fuente"] = voz_fuente
            if voz_fuente and voz_fuente not in MOTOR.VOZ_AUTORIZADA_COMERCIAL:
                job["aviso_voz"] = ("VOZ NO AUTORIZADA COMERCIAL (fuente=%s): "
                                    "no publicar sin autorizacion (E70.1b)"
                                    % voz_fuente)
        # 2) Video base segun preset (mismo motor que el agente de YouTube)
        # Prioridad: (a) archivo adjunto local del usuario, (b) broll_real
        # descargado gratis por termino de busqueda, (c) fondo generado por Remotion.
        base = os.path.join(d, "base.mp4")
        archivo = job.get("archivo", "")
        termino_broll = job.get("termino_broll", "")
        if archivo:
            seg_base = MOTOR.duracion(voz_mp3) if voz_mp3 else float(job.get("hook_seg", 4))
            seg_base = max(4.0, min(60.0, seg_base))
            MOTOR.preparar_base_archivo(archivo, seg_base, base)
        elif termino_broll:
            # broll_real: descargar footage gratis por palabra clave
            seg_base = MOTOR.duracion(voz_mp3) if voz_mp3 else float(job.get("hook_seg", 4))
            seg_base = max(4.0, min(60.0, seg_base))
            try:
                res = MOTOR.descargar_broll(termino_broll, base, seg_base)
                if res is None:
                    job["aviso"] = "broll_real no disponible (sin internet o sin fuente gratis). Usando fondo generado."
                    raise RuntimeError("broll sin fuente")
            except Exception as ex:
                job["aviso"] = job.get("aviso", "") + " broll fallo: %s" % safe(ex)[:100]
                if preset == "main720prev":
                    MOTOR.render_main(ROOT, base, preview=True)
                elif preset == "main1080":
                    MOTOR.render_main(ROOT, base, preview=False)
                elif preset == "hook_a10":
                    MOTOR.render_hook(texto, job.get("hook_preset", "sports"),
                                      job.get("hook_seg", 4), base)
                elif preset == "short_voz":
                    seg = MOTOR.duracion(voz_mp3) if voz_mp3 else float(job.get("hook_seg", 4))
                    seg = max(4.0, min(30.0, seg))
                    MUNDOS = {"apertura": 0, "mundo1": 300, "mundo2": 630, "mundo3": 960}
                    desde = MUNDOS.get(job.get("mundo", "apertura"), 0)
                    try:
                        MOTOR.render_short(ROOT, base, desde=desde, segundos=seg)
                    except Exception as ex2:
                        job["aviso"] = job.get("aviso", "") + " Short fallback A10: %s" % safe(ex2)[:120]
                        MOTOR.render_hook(texto or brief[:60], job.get("hook_preset", "sports"),
                                          seg, base)
                elif preset == "largo_voz":
                    MOTOR.render_main(ROOT, base, preview=False)
                else:
                    raise RuntimeError("preset desconocido: %s" % preset)
        elif preset == "main720prev":
            MOTOR.render_main(ROOT, base, preview=True)
        elif preset == "main1080":
            MOTOR.render_main(ROOT, base, preview=False)
        elif preset == "hook_a10":
            MOTOR.render_hook(texto, job.get("hook_preset", "sports"),
                              job.get("hook_seg", 4), base)
        elif preset == "short_voz":
            seg = MOTOR.duracion(voz_mp3) if voz_mp3 else float(job.get("hook_seg", 4))
            seg = max(4.0, min(30.0, seg))
            # VERTICAL REAL con el motor WebGL original (composicion `Short`).
            # Antes usaba render_hook (texto+zoompan en ffmpeg) = video "basico".
            # mundo: 0 apertura / 300 morfo1 / 630 morfo2 / 960 morfo3.
            MUNDOS = {"apertura": 0, "mundo1": 300, "mundo2": 630, "mundo3": 960}
            desde = MUNDOS.get(job.get("mundo", "apertura"), 0)
            try:
                MOTOR.render_short(ROOT, base, desde=desde, segundos=seg)
            except Exception as ex:
                # fail-soft: si Remotion falla, cae al hook A10 (como antes)
                job["aviso"] = "Short Remotion fallo, fallback A10: %s" % safe(ex)[:120]
                MOTOR.render_hook(texto or brief[:60], job.get("hook_preset", "sports"),
                                  seg, base)
        elif preset == "largo_voz":
            MOTOR.render_main(ROOT, base, preview=False)
        else:
            raise RuntimeError("preset desconocido: %s" % preset)
        cur = base
        # 2b) FACULTADES estilo Higgsfield (gratis): camara, speed ramp,
        # grado de color, textura (grano/viñeta/halacion). Se aplican sobre
        # el video base ANTES de la voz. La rampa se ignora si hay voz.
        if (job.get("camara", "nada") != "nada"
                or job.get("rampa", "nada") != "nada"
                or job.get("grado", "natural") != "natural"
                or job.get("textura", "nada") != "nada"
                or job.get("marco", "nada") != "nada"
                or job.get("color_sel", "nada") != "nada"
                or job.get("slowmo", "nada") != "nada"
                or job.get("beat_cut", "nada") != "nada"
                or job.get("sound_design", "nada") != "nada"):
            con_fac = os.path.join(d, "facultades.mp4")
            MOTOR.aplicar_facultades(base, con_fac,
                                    camara=job.get("camara", "nada"),
                                    rampa=job.get("rampa", "nada"),
                                    grado=job.get("grado", "natural"),
                                    textura=job.get("textura", "nada"),
                                    con_voz=bool(voz_mp3),
                                    marco=job.get("marco", "nada"),
                                    color_sel=job.get("color_sel", "nada"),
                                    slowmo=job.get("slowmo", "nada"),
                                    beat_cut=job.get("beat_cut", "nada"),
                                    sound_design=job.get("sound_design", "nada"))
            cur = con_fac
        # 3) Voz sobre video (musica baja) o sin musica
        # Musica de fondo
        musica_val = job.get("musica", "original")
        if voz_mp3:
            paso = os.path.join(d, "paso1.mp4")
            MOTOR.mux_voz(cur, voz_mp3, paso,
                          musica_baja=(musica_val != "sin_musica"),
                          musica_tipo=musica_val,
                          sound_design=job.get("sound_design", "nada"))
            cur = paso
        elif musica_val == "sin_musica" and preset.startswith("main"):
            paso = os.path.join(d, "paso1.mp4")
            MOTOR.sin_audio(cur, paso)
            cur = paso
        # 4) Subtitulos: archivo SRT y/o quemados
        subs_val = job.get("subs", "ninguno")
        subs_tipo = job.get("subs_tipo", "quemados")
        if subs_val in ("quemados", "destacados", "archivo"):
            srt_src = os.path.join(d, "subs_gen.srt")
            txt_sub = guion or texto
            if txt_sub:
                dur = MOTOR.duracion(voz_mp3) if voz_mp3 else MOTOR.duracion(cur)
                MOTOR.generar_srt(txt_sub, srt_src, dur, tipo=subs_tipo)
                shutil.copy(srt_src, os.path.join(d, "subtitulos.srt"))
                job["srt"] = "subtitulos.srt"
                if subs_val in ("quemados", "destacados"):
                    paso = os.path.join(d, "paso2.mp4")
                    MOTOR.quemar_subs(cur, os.path.join(d, "subtitulos.srt"), paso,
                                      tipo=subs_tipo)
                    cur = paso
        if os.path.abspath(cur) != os.path.abspath(out_mp4):
            shutil.copy(cur, out_mp4)
        ok = os.path.isfile(out_mp4) and os.path.getsize(out_mp4) > 10000
        job["status"] = "done" if ok else "error"
        if not ok:
            job["error"] = "el render no produjo un mp4 valido"
    except Exception as ex:
        job.update(status="error", error=safe(ex)[:300])
    job["ended"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_job(job)


def new_job(name, preset, texto, brief="", guion="", voz="ninguna",
            musica="original", subs="ninguno", archivo="", hook_seg=4,
            hook_preset="sports", subs_tipo="quemados",
            mundo="apertura", camara="nada", rampa="nada",
            grado="natural", textura="nada", marco="nada",
            color_sel="nada", slowmo="nada", beat_cut="nada", sound_design="nada",
            termino_broll=""):
    jid = time.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    job = {"id": jid, "name": san_name(name), "preset": preset,
           "texto": str(texto or "")[:120], "status": "queued",
           "brief": str(brief or "")[:2000], "guion": str(guion or "")[:4000],
           "voz": voz, "musica": musica, "subs": subs, "archivo": archivo,
           "subs_tipo": subs_tipo, "hook_seg": hook_seg, "hook_preset": hook_preset, "srt": "",
           "mundo": mundo, "camara": camara, "rampa": rampa,
           "grado": grado, "textura": textura, "marco": marco,
           "color_sel": color_sel, "slowmo": slowmo, "beat_cut": beat_cut,
           "sound_design": sound_design,
           "termino_broll": str(termino_broll or "")[:200],
           "aviso": "",
           "created": time.strftime("%Y-%m-%d %H:%M:%S"), "started": "", "ended": "",
           "error": "", "video": "video.mp4"}
    save_job(job)
    Q.put(job)
    return job


UI = """<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'>
<title>Editor fractal-film (gratis)</title>
<style>body{font-family:Segoe UI,Arial,sans-serif;background:#0f1419;color:#e6edf3;margin:0;padding:20px}
h1{font-size:20px}h2{font-size:15px;color:#7ee787}.card{background:#161b22;border-radius:10px;padding:14px;margin:12px 0}
input,select,textarea{background:#0d1117;color:#e6edf3;border:1px solid #30363d;border-radius:6px;padding:8px;margin:4px;vertical-align:top}
button{background:#238636;color:#fff;border:0;border-radius:6px;padding:9px 16px;cursor:pointer;font-weight:700}
button:hover{background:#2ea043}.ok{color:#3fb950}.bad{color:#f85149}.warn{color:#d29922}.sub{color:#8b949e;font-size:12px}
video{max-width:100%;border-radius:8px;background:#000}table{width:100%;border-collapse:collapse;font-size:13px}
td,th{border-bottom:1px solid #21262d;padding:6px;text-align:left}</style></head><body>
<h1>Editor de video fractal-film</h1>
<p class='sub'>Render gratis con el motor ORIGINAL (Remotion WebGL 1080p, tambien vertical 1080x1920).
Facultades estilo Higgsfield: camara, speed ramp, grado de color, textura. Un render a la vez.
Al terminar, el video aparece abajo para ver/descargar.</p>
<div class='card'><h2>Nuevo render</h2>
<label>Nombre <input id='nombre' value='mi-video' size='24'></label>
<label>Preset <select id='preset'>
<option value='main720prev'>Preview 720p 15s (rapido)</option>
<option value='main1080'>Completo 1080p 45s (calidad final)</option>
<option value='hook_a10'>Hook A10 vertical (texto gancho)</option>
<option value='short_voz'>Short vertical CON VOZ + subtitulos</option>
<option value='largo_voz'>Video largo 1080p CON VOZ (guion)</option></select></label><br>
<label>Texto gancho en pantalla <input id='texto' value='TU NEGOCIO NECESITA VIDEO' size='36'></label><br>
<label>Describi el material que queres (tema, estilo, para quien es)<br>
<textarea id='brief' rows='3' cols='70' placeholder='Ej: video corto para anunciar mi peluqueria, tono alegre, mostrar el local y la oferta del sabado...'></textarea></label><br>
<label>Guion de voz (si no lo escribis, se usa la descripcion)<br>
<textarea id='guion' rows='3' cols='70' placeholder='Ej: Bienvenidos. Hoy te muestro como renovar tu look con 20 por ciento de descuento...'></textarea></label><br>
<label>Voz <select id='voz'>
<option value='ninguna'>Sin voz</option>
<option value='es_f'>Espanol femenina (neural)</option>
<option value='es_m'>Espanol masculina (neural)</option>
<option value='en_f'>English female</option>
<option value='en_m'>English male</option>
<option value='pt_f'>Portugues (Brasil) femenina (neural)</option>
<option value='pt_m'>Portugues (Brasil) masculino (neural)</option></select></label>
<label>Musica de fondo <select id='musica'>
<option value='original'>Original (voz sobre musica baja)</option>
<option value='sin_musica'>Sin musica (solo voz)</option>
<option value='suave'>Suave (ambiente relajado)</option>
<option value='energetica'>Energetica (ritmo rapido)</option>
<option value='corporativa'>Corporativa (institucional)</option></select></label>
<label>Tipo de subtitulos <select id='subs'>
<option value='ninguno'>Ninguno</option>
<option value='quemados'>Quemados (clasicos, blanco)</option>
<option value='destacados'>Destacados (con color acento, estilo karaoke)</option>
<option value='archivo'>Archivo SRT descargable</option></select></label><br>
<label>Adjuntar imagen o video (ruta del archivo en tu PC)<br>
<input id='archivo' type='text' size='40' placeholder='Ej: C:/Fotos/mi-foto.jpg o C:/Videos/mi-clip.mp4'></label><br>
<label>B-roll real gratis (buscar por palabra clave, ej: "cafe barcelona", "ferrari rojo")<br>
<input id='termino_broll' type='text' size='40' placeholder='Descarga footage gratis de Pollinations/Pexels'></label><br>
<span class='sub'>Prioridad: archivo adjunto > broll_real gratis > fondo generado (Remotion). Costo USD 0.</span><br>
<label>Estilo hook <select id='hook_preset'>
<option value='sports'>Deportes / energia</option>
<option value='facts'>Datos curiosos</option>
<option value='tech'>Tecnologia</option></select></label>
<label>Segundos hook <select id='hook_seg'>
<option value='4'>4s</option><option value='6'>6s</option><option value='10'>10s</option></select></label><br>
<div class='card' style='background:#0d1117'>
<b style='color:#7ee787'>Facultades estilo Higgsfield (gratis)</b><br>
<label>Mundo del Short <select id='mundo'>
<option value='apertura'>Apertura (orbita)</option>
<option value='mundo1'>Mundo 1 (morfo 0-1)</option>
<option value='mundo2'>Mundo 2 (morfo 1-2)</option>
<option value='mundo3'>Mundo 3 (morfo 2-3)</option></select></label>
<label>Camara <select id='camara'>
<option value='nada'>Sin movimiento</option>
<option value='push'>Push-in (acercar)</option>
<option value='pull'>Pull-out (alejar)</option>
<option value='pan_der'>Pan derecha</option>
<option value='pan_izq'>Pan izquierda</option>
<option value='subir'>Subir</option>
<option value='bajar'>Bajar</option>
<option value='zoom_punch'>Zoom punch (gancho)</option></select></label>
<label>Speed ramp <select id='rampa'>
<option value='nada'>Sin rampa</option>
<option value='suave'>Suave (lento-rapido)</option>
<option value='fuerte'>Fuerte (muy lento-muy rapido)</option>
<option value='inversa'>Inversa (rapido-lento, remate)</option></select></label>
<label>Grado de color <select id='grado'>
<option value='natural'>Natural</option>
<option value='cine'>Cine (teal-orange)</option>
<option value='calido'>Calido</option>
<option value='frio'>Frio</option>
<option value='noir'>Noir (blanco y negro)</option>
<option value='vibrante'>Vibrante</option>
<option value='vintage'>Vintage</option>
<option value='oro'>Oro (hora dorada)</option>
<option value='platino'>Platino (frio, negros profundos)</option>
<option value='teal_orange'>Teal &amp; Orange (blockbuster)</option>
<option value='lujo'>LUJO (Rolex/Lamborghini)</option></select></label>
<label>Textura <select id='textura'>
<option value='nada'>Sin textura</option>
<option value='suave'>Grano + vineta suave</option>
<option value='fuerte'>Grano + vineta fuerte</option>
<option value='halacion'>Halacion cinematografica</option></select></label>
<label>Marco <select id='marco'>
<option value='nada'>Sin marco</option>
<option value='letterbox'>Letterbox (ventana 16:9)</option>
<option value='bars_suaves'>Barras finas (reel de lujo)</option></select></label><br>
<label>Color selectivo <select id='color_sel'>
<option value='nada'>Sin color selectivo</option>
<option value='rojo'>Rojo (estilo Lamborghini)</option>
<option value='azul'>Azul</option>
<option value='verde'>Verde</option>
<option value='amarillo'>Amarillo</option>
<option value='naranja'>Naranja</option>
<option value='morado'>Morado</option></select></label><br>
<label>Slow motion <select id='slowmo'>
<option value='nada'>Sin slow motion</option>
<option value='lento'>Lento (50%)</option>
<option value='muy_lento'>Muy lento (33%)</option>
<option value='cinetico'>Cinetico (25%)</option></select></label><br>
<label>Cortes al beat <select id='beat_cut'>
<option value='nada'>Sin cortes</option>
<option value='rapido'>Rapidos (0.4s)</option>
<option value='dinamico'>Dinamicos (0.25s)</option></select></label><br>
<label>Sound design <select id='sound_design'>
<option value='nada'>Sin sonido extra</option>
<option value='riser'>Riser (tono ascendente, gancho)</option>
<option value='hit'>Hit (golpe de impacto)</option>
<option value='transicion'>Transicion (riser + hit)</option></select></label><br>
<span class='sub'>Slow motion, cortes al beat y speed ramp se ignoran si hay voz (desfasarían el audio).</span>
</div>
<button id='go'>Renderizar</button> <span id='msg' class='sub'></span></div>
<div class='card'><h2>Trabajos</h2><div id='lista'>cargando...</div></div>
<script>
async function refresh(){
  const r = await fetch('/api/jobs'); const jobs = await r.json();
  let h = '<table><tr><th>Nombre</th><th>Preset</th><th>Estado</th><th>Video</th></tr>';
  for (const j of jobs.slice().reverse()){
    const cls = j.status==='done'?'ok':(j.status==='error'?'bad':'warn');
    const links = j.status==='done' ? "<div class=sub><a href='/files/"+j.id+"/video.mp4' download>descargar video</a> | <a href='/files/"+j.id+"/brief.txt' download>brief</a>"+(j.srt?" | <a href='/files/"+j.id+"/subtitulos.srt' download>subtitulos.srt</a>":'')+"</div>" : '';
    const vid = j.status==='done' ? "<video controls preload='metadata' src='/files/"+j.id+"/video.mp4'></video>"+links : '';
    const voz = j.voz_fuente ? '<div class=sub>voz: '+j.voz_fuente+(j.aviso_voz?' — <b style="color:#c00">'+j.aviso_voz+'</b>':'')+'</div>' : '';
    h += '<tr><td>'+j.name+'<div class=sub>'+j.id+'</div></td><td>'+j.preset+'</td><td class='+cls+'>'+j.status+(j.error?'<div class=sub>'+j.error+'</div>':'')+voz+'</td><td>'+vid+'</td></tr>';
  }
  document.getElementById('lista').innerHTML = h + '</table>';
}
document.getElementById('go').onclick = async () => {
  const body = {name: document.getElementById('nombre').value,
                preset: document.getElementById('preset').value,
                texto: document.getElementById('texto').value,
                brief: document.getElementById('brief').value,
                guion: document.getElementById('guion').value,
                voz: document.getElementById('voz').value,
                musica: document.getElementById('musica').value,
                subs: document.getElementById('subs').value,
                subs_tipo: document.getElementById('subs').value,
                archivo: document.getElementById('archivo').value,
                termino_broll: document.getElementById('termino_broll').value,
                hook_preset: document.getElementById('hook_preset').value,
                hook_seg: parseInt(document.getElementById('hook_seg').value),
                mundo: document.getElementById('mundo').value,
                camara: document.getElementById('camara').value,
                rampa: document.getElementById('rampa').value,
                grado: document.getElementById('grado').value,
                textura: document.getElementById('textura').value,
                marco: document.getElementById('marco').value,
                color_sel: document.getElementById('color_sel').value,
                slowmo: document.getElementById('slowmo').value,
                beat_cut: document.getElementById('beat_cut').value,
                sound_design: document.getElementById('sound_design').value};
  const r = await fetch('/api/jobs', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body)});
  document.getElementById('msg').textContent = r.ok ? 'en cola...' : 'error al crear';
  refresh();
};
setInterval(refresh, 3000); refresh();
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=True).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path).path
        if u == "/":
            b = UI.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        elif u == "/api/jobs":
            self._json(load_jobs())
        elif u.startswith("/files/"):
            partes = u.split("/")
            jid = partes[2] if len(partes) > 2 else ""
            fname = partes[3] if len(partes) > 3 else ""
            if not re.fullmatch(r"[A-Za-z0-9_]+", jid) or \
                    fname not in ("video.mp4", "brief.txt", "subtitulos.srt"):
                return self._json({"error": "id/archivo invalido"}, 400)
            p = os.path.join(job_path(jid), fname)
            if not os.path.isfile(p):
                return self._json({"error": "no existe"}, 404)
            self._serve_file(p)
        else:
            self._json({"error": "404"}, 404)

    def do_POST(self):
        u = urlparse(self.path).path
        if u != "/api/jobs":
            return self._json({"error": "404"}, 404)
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self._json({"error": "json invalido"}, 400)
        preset = body.get("preset", "main720prev")
        if preset not in ("main1080", "main720prev", "hook_a10", "short_voz", "largo_voz"):
            return self._json({"error": "preset invalido"}, 400)
        voz = body.get("voz", "ninguna")
        if voz != "ninguna" and voz not in MOTOR.VOCES:
            return self._json({"error": "voz invalida"}, 400)
        musica = body.get("musica", "original")
        if musica not in ("original", "sin_musica", "suave", "energetica", "corporativa"):
            return self._json({"error": "musica invalida"}, 400)
        subs = body.get("subs", "ninguno")
        if subs not in ("ninguno", "quemados", "destacados", "archivo"):
            return self._json({"error": "subs invalido"}, 400)
        # subs_tipo define el ESTILO (quemados/destacados). La UI manda el mismo
        # valor que "subs", que puede ser ninguno/archivo -> ahi se deriva el
        # estilo para no rechazar la peticion (antes daba 400 en 2 de 4 opciones).
        # Si NO viene el campo, se deriva de "subs" (antes caia siempre a
        # "quemados" aunque subs=destacados -> estilo equivocado en llamadas API).
        if "subs_tipo" in body:
            subs_tipo = body.get("subs_tipo", "quemados")
        else:
            subs_tipo = subs
        if subs_tipo not in ("quemados", "destacados"):
            subs_tipo = "destacados" if subs == "destacados" else "quemados"
        hook_preset = body.get("hook_preset", "sports")
        if hook_preset not in ("sports", "facts", "tech"):
            return self._json({"error": "hook_preset invalido"}, 400)
        try:
            hook_seg = max(2, min(30, int(body.get("hook_seg", 4))))
        except Exception:
            hook_seg = 4
        archivo = str(body.get("archivo", "")).strip()
        if archivo and not os.path.isfile(archivo):
            return self._json({"error": "el archivo adjunto no existe: " + archivo}, 400)
        # Facultades estilo Higgsfield (gratis) + mundo del Short vertical
        mundo = body.get("mundo", "apertura")
        if mundo not in ("apertura", "mundo1", "mundo2", "mundo3"):
            return self._json({"error": "mundo invalido"}, 400)
        camara = body.get("camara", "nada")
        if camara not in MOTOR.CAMARAS:
            return self._json({"error": "camara invalida"}, 400)
        rampa = body.get("rampa", "nada")
        if rampa not in MOTOR.RAMPAS:
            return self._json({"error": "rampa invalida"}, 400)
        grado = body.get("grado", "natural")
        if grado not in MOTOR.GRADOS:
            return self._json({"error": "grado invalido"}, 400)
        textura = body.get("textura", "nada")
        if textura not in MOTOR.TEXTURAS:
            return self._json({"error": "textura invalida"}, 400)
        marco = body.get("marco", "nada")
        if marco not in MOTOR.MARCOS:
            return self._json({"error": "marco invalido"}, 400)
        # broll_real: termino de busqueda opcional (sin validacion estricta, texto libre)
        termino_broll = str(body.get("termino_broll", "")).strip()[:200]
        # --- E53: nuevas facultades ---
        color_sel = body.get("color_sel", "nada")
        if color_sel not in MOTOR.COLOR_SELECTIVO:
            return self._json({"error": "color_sel invalido"}, 400)
        slowmo = body.get("slowmo", "nada")
        if slowmo not in MOTOR.SLOWMO:
            return self._json({"error": "slowmo invalido"}, 400)
        beat_cut = body.get("beat_cut", "nada")
        if beat_cut not in MOTOR.BEAT_CUT:
            return self._json({"error": "beat_cut invalido"}, 400)
        sound_design = body.get("sound_design", "nada")
        if sound_design not in MOTOR.SOUND_DESIGN:
            return self._json({"error": "sound_design invalido"}, 400)
        job = new_job(body.get("name", "trabajo"), preset, body.get("texto", ""),
                      brief=body.get("brief", ""), guion=body.get("guion", ""),
                      voz=voz, musica=musica, subs=subs, archivo=archivo,
                      subs_tipo=subs_tipo,
                      hook_seg=hook_seg, hook_preset=hook_preset,
                      mundo=mundo, camara=camara, rampa=rampa,
                      grado=grado, textura=textura, marco=marco,
                      color_sel=color_sel, slowmo=slowmo, beat_cut=beat_cut,
                      sound_design=sound_design, termino_broll=termino_broll)
        self._json(job, 201)

    def _serve_file(self, p):
        size = os.path.getsize(p)
        if not p.endswith(".mp4"):
            ctype = "text/plain; charset=utf-8" if p.endswith(".txt") else "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(size))
            self.end_headers()
            with open(p, "rb") as f:
                self.wfile.write(f.read())
            return
        rng = self.headers.get("Range", "")
        m = re.match(r"bytes=(\d+)-(\d*)", rng or "")
        start, end = (int(m.group(1)), int(m.group(2)) if m.group(2) else size - 1) if m else (0, size - 1)
        end = min(end, size - 1)
        self.send_response(206 if m else 200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        with open(p, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(65536, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)


def serve(port):
    WORKER_ON.set()
    t = threading.Thread(target=worker, daemon=True)
    t.start()
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    print(safe("EDITOR en http://127.0.0.1:%d (Ctrl+C para parar)" % port))
    try:
        srv.serve_forever()
    finally:
        WORKER_ON.clear()
    return 0


def selftest():
    import urllib.request
    WORKER_ON.set()
    threading.Thread(target=worker, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        ui = urllib.request.urlopen("http://127.0.0.1:%d/" % port, timeout=10).read().decode("utf-8")
        assert "Editor de video" in ui
        # trabajo real por HTTP: short con voz + subs quemados + brief (v2)
        req = urllib.request.Request("http://127.0.0.1:%d/api/jobs" % port,
                                     data=json.dumps({"name": "test-v2", "preset": "short_voz",
                                                      "texto": "EDITOR V2 TEST",
                                                      "brief": "prueba short con voz",
                                                      "guion": "Prueba de voz en el editor nuevo.",
                                                      "voz": "es_f", "musica": "original",
                                                      "subs": "quemados",
                                                      "hook_preset": "tech",
                                                      "hook_seg": 4}).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        job = json.loads(urllib.request.urlopen(req, timeout=10).read())
        for _ in range(60):
            time.sleep(2)
            jobs = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/api/jobs" % port, timeout=10).read())
            cur = [j for j in jobs if j["id"] == job["id"]][0]
            if cur["status"] in ("done", "error"):
                break
        assert cur["status"] == "done", cur
        mp4 = os.path.join(job_path(job["id"]), "video.mp4")
        assert os.path.getsize(mp4) > 10000
        assert os.path.isfile(os.path.join(job_path(job["id"]), "brief.txt"))
        assert os.path.isfile(os.path.join(job_path(job["id"]), "subtitulos.srt"))
        print(safe("TEST OK a28 v2: UI + POST + short_voz (voz+subs) done (%d bytes)"
                   % os.path.getsize(mp4)))
        return 0
    finally:
        srv.shutdown()
        WORKER_ON.clear()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--puerto", type=int, default=8765)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    return selftest() if a.test else serve(a.puerto)


if __name__ == "__main__":
    sys.exit(main())
