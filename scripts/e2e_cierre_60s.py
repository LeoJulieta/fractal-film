# -*- coding: utf-8 -*-
"""
e2e_cierre_60s.py - Gates de cierre E2E para los runs de 60s (P0 ChatGPT).

Verifica por run (G1-G8) y globalmente (G9-G10):

  G1  video_final.mp4 existe y no esta vacio
  G2  resolucion 1080x1920 (vertical Shorts)
  G3  duracion 55-65 s (~60s)
  G4  codecs h264 + aac
  G5  audio POR CONTENIDO OK (scripts/audio_validacion.py, subscore >= 36/40)
  G6  A13 coherente con resumen_run.json:
        - cine    -> pasos.mejoras_cinematograficas == APPLIED (+ con_cine.mp4)
        - no-cine -> pasos.mejoras_cinematograficas == DISABLED
      y si APPLIED, recomputa PSNR (<=45 dB = diferencia real)
  G7  informe de calidad: puntuacion >= 70 y listo_para_publicar == true
  G8  SHA-256 del video (registrado en manifiesto)
  G9  (global) regresion scripts/test_regresion_autoevolucion.py = 40 PASS / 0 FAIL
  G10 (global) comparacion cine vs no-cine: PSNR primeros 5s < 45 dB
      (diferencia real verificable; si no, los "dos resultados" son el mismo)

Uso:
  python scripts/e2e_cierre_60s.py --cine run_20261218_175415_44ab6e \
                                   --nocine run_20261218_184054_707bf8

Salida: informe out/e2e_cierre/informe_<ts>.json + MANIFIESTO_SHA256.txt
Exit 0 = todos los gates PASS; 1 = al menos un FAIL.
Costo USD 0. Solo lectura (no modifica runs ni motor).
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from audio_validacion import analizar_audio  # noqa: E402

RUNS_BASE = os.path.join(ROOT, "out", "orquestador_shorts")
OUT_BASE = os.path.join(ROOT, "out", "e2e_cierre")

DUR_MIN, DUR_MAX = 55.0, 65.0
PSNR_UMBRAL = 45.0  # <= a esto = diferencia real (ver a38.verificar_a13)
SCORE_MIN = 70
AUDIO_MIN = 36  # subscore 0-40


def safe(s):
    try:
        return str(s)
    except Exception:
        return repr(s)


def run_cmd(cmd, timeout=600):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout,
                           cwd=ROOT)
        out = (p.stdout or b"") + (p.stderr or b"")
        return p.returncode, out.decode("utf-8", "replace")
    except Exception as e:
        return 127, "ERROR: %s" % e


def sha256_archivo(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def ffprobe_info(video):
    rc, out = run_cmd([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", video])
    if rc != 0:
        return None
    try:
        return json.loads(out)
    except Exception:
        return None


def duracion_y_codecs(info):
    """Devuelve (duracion, ancho, alto, codec_v, codec_a) o Nones."""
    dur = ancho = alto = cv = ca = None
    if not info:
        return dur, ancho, alto, cv, ca
    try:
        dur = float(info.get("format", {}).get("duration"))
    except Exception:
        pass
    for st in info.get("streams", []):
        if st.get("codec_type") == "video" and cv is None:
            cv = st.get("codec_name")
            ancho = st.get("width")
            alto = st.get("height")
        elif st.get("codec_type") == "audio" and ca is None:
            ca = st.get("codec_name")
    return dur, ancho, alto, cv, ca


def psnr_entre(a, b, segundos=5.0):
    """PSNR promedio de los primeros `segundos` entre dos videos."""
    filt = ("[0:v]trim=0:%s,setpts=PTS-STARTPTS[a];"
            "[1:v]trim=0:%s,setpts=PTS-STARTPTS[b];"
            "[a][b]psnr" % (segundos, segundos))
    rc, out = run_cmd([
        "ffmpeg", "-hide_banner", "-i", a, "-i", b,
        "-filter_complex", filt, "-an", "-f", "null", "-"], timeout=300)
    m = re.search(r"average:([0-9.inf]+)", out)
    if not m:
        return None
    val = m.group(1)
    if val == "inf":
        return float("inf")
    try:
        return float(val)
    except Exception:
        return None


def gate(nombre, ok, detalle):
    return {"gate": nombre, "ok": bool(ok), "detalle": safe(detalle)}


def evaluar_run(run_id, modo):
    """G1-G8 para un run. modo: 'cine' | 'nocine'."""
    res = {"run_id": run_id, "modo": modo, "gates": []}
    base = os.path.join(RUNS_BASE, run_id)
    video = os.path.join(base, "video_final.mp4")
    resumen_path = os.path.join(base, "resumen_run.json")

    # G1
    if not (os.path.isfile(video) and os.path.getsize(video) > 0):
        res["gates"].append(gate("G1_existe", False,
                                 "video_final.mp4 ausente o vacio"))
        return res
    tam = os.path.getsize(video)
    res["gates"].append(gate("G1_existe", True,
                             "%d bytes" % tam))

    # G2/G3/G4
    info = ffprobe_info(video)
    dur, ancho, alto, cv, ca = duracion_y_codecs(info)
    res["gates"].append(gate(
        "G2_resolucion", ancho == 1080 and alto == 1920,
        "%sx%s (esperado 1080x1920)" % (ancho, alto)))
    res["gates"].append(gate(
        "G3_duracion", dur is not None and DUR_MIN <= dur <= DUR_MAX,
        "%ss (rango %s-%ss)" % (dur, DUR_MIN, DUR_MAX)))
    res["gates"].append(gate(
        "G4_codecs", cv == "h264" and ca == "aac",
        "video=%s audio=%s (esperado h264/aac)" % (cv, ca)))

    # G5 audio por contenido
    try:
        a = analizar_audio(video, duracion_video=dur)
        res["audio"] = {"estado": a.get("estado"),
                        "subscore": a.get("subscore"),
                        "detalles": a.get("detalles", [])}
        res["gates"].append(gate(
            "G5_audio_contenido",
            a.get("estado") == "OK" and (a.get("subscore") or 0) >= AUDIO_MIN,
            "estado=%s subscore=%s/40" % (a.get("estado"), a.get("subscore"))))
    except Exception as e:
        res["gates"].append(gate("G5_audio_contenido", False,
                                 "error analizando audio: %s" % e))

    # G6 A13 coherente
    esperado = "APPLIED" if modo == "cine" else "DISABLED"
    estado_a13 = None
    cine_mp4 = os.path.join(base, "con_cine.mp4")
    if os.path.isfile(resumen_path):
        try:
            with open(resumen_path, encoding="utf-8") as f:
                rj = json.load(f)
            estado_a13 = (rj.get("pasos") or {}).get(
                "mejoras_cinematograficas")
            res["tema"] = rj.get("tema")
            res["informe_calidad"] = (rj.get("informe_calidad") or {})
        except Exception as e:
            res["gates"].append(gate("G6_a13", False,
                                     "resumen_run ilegible: %s" % e))
            rj = None
    else:
        rj = None
        res["gates"].append(gate("G6_a13", False, "resumen_run.json ausente"))

    if rj is not None:
        ok_estado = estado_a13 == esperado
        detalle = "estado=%s (esperado %s)" % (estado_a13, esperado)
        ok_extra = True
        if modo == "cine":
            if not os.path.isfile(cine_mp4):
                ok_extra = False
                detalle += "; con_cine.mp4 AUSENTE"
            else:
                # Cadena de evidencia (runs nuevos guardan a13_evidencia en
                # resumen; runs viejos la recomputamos):
                #   a) con_facultades.mp4 -> con_cine.mp4 : PSNR <= 45
                #      (A13 cambio pixeles de verdad)
                #   b) sin con_facultades: video_final vs con_cine:
                #      inf o <= 45 = el final HEREDA la salida de A13
                #      (mux con -c:v copy); la diferencia real contra el run
                #      no-cine la aporta G10.
                ev = rj.get("a13_evidencia") or {}
                if ev.get("aplicado") and ev.get("psnr_promedio") is not None:
                    p = ev["psnr_promedio"]
                    res["psnr_a13"] = p
                    ok_extra = p <= PSNR_UMBRAL
                    detalle += "; a13_evidencia resumen: PSNR %s dB" % p
                else:
                    con_fac = os.path.join(base, "con_facultades.mp4")
                    if os.path.isfile(con_fac):
                        p = psnr_entre(con_fac, cine_mp4)
                        res["psnr_a13"] = p
                        if p is None:
                            ok_extra = False
                            detalle += "; PSNR no calculable"
                        elif p == float("inf") or p > PSNR_UMBRAL:
                            ok_extra = False
                            detalle += "; PSNR %s > %s (A13 no aplico)" % (
                                "inf" if p == float("inf") else round(p, 2),
                                PSNR_UMBRAL)
                        else:
                            detalle += "; PSNR %.2f dB (A13 cambio imagen)" % p
                    else:
                        # con_facultades ausente: verificar herencia
                        p = psnr_entre(video, cine_mp4)
                        res["psnr_a13_herencia"] = (
                            "inf" if p == float("inf") else p)
                        if p is None:
                            ok_extra = False
                            detalle += "; herencia no comprobable"
                        elif p == float("inf") or p <= PSNR_UMBRAL:
                            detalle += ("; con_facultades.mp4 ausente -> "
                                        "herencia video_final<-con_cine OK "
                                        "(PSNR %s); diferencia real via G10"
                                        % ("inf" if p == float("inf")
                                           else round(p, 2)))
                        else:
                            ok_extra = False
                            detalle += ("; video_final NO hereda de con_cine "
                                        "(PSNR %.2f)" % p)
        res["gates"].append(gate("G6_a13", ok_estado and ok_extra, detalle))

    # G7 calidad
    ic = res.get("informe_calidad") or {}
    punt = ic.get("puntuacion")
    listo = ic.get("listo_para_publicar")
    res["gates"].append(gate(
        "G7_calidad", punt is not None and punt >= SCORE_MIN and listo is True,
        "puntuacion=%s listo_para_publicar=%s" % (punt, listo)))

    # G8 SHA-256
    try:
        res["sha256"] = sha256_archivo(video)
        res["gates"].append(gate("G8_sha256", True, res["sha256"]))
    except Exception as e:
        res["gates"].append(gate("G8_sha256", False, str(e)))

    res["video"] = video
    res["duracion"] = dur
    return res


def gate_regresion():
    rc, out = run_cmd([sys.executable,
                       os.path.join("scripts",
                                    "test_regresion_autoevolucion.py")],
                      timeout=900)
    # Resumen oficial: "=== RESULTADO: 40 PASS, 0 FAIL ===" (contar PASS/FAIL
    # sueltos en todo el output daria 41/1 por la propia linea "0 FAIL").
    m = re.search(r"RESULTADO:\s*(\d+)\s*PASS,\s*(\d+)\s*FAIL", out)
    if m:
        n_pass, n_fail = int(m.group(1)), int(m.group(2))
    else:
        n_pass = len(re.findall(r"^\s*PASS:", out, re.M))
        n_fail = len(re.findall(r"^\s*FAIL:", out, re.M))
    ok = rc == 0 and n_fail == 0 and n_pass >= 40
    return gate("G9_regresion_40", ok,
                "%d PASS / %d FAIL (rc=%s)" % (n_pass, n_fail, rc))


def gate_comparacion(res_cine, res_nocine):
    vc = res_cine.get("video")
    vn = res_nocine.get("video")
    if not (vc and vn and os.path.isfile(vc) and os.path.isfile(vn)):
        return gate("G10_comparacion", False, "faltan videos para comparar")
    p = psnr_entre(vc, vn)
    if p is None:
        return gate("G10_comparacion", False, "PSNR no calculable")
    if p == float("inf") or p > PSNR_UMBRAL:
        return gate("G10_comparacion", False,
                    "PSNR %s dB >= %s: los dos resultados son practicamente "
                    "identicos" % ("inf" if p == float("inf") else round(p, 2),
                                   PSNR_UMBRAL))
    return gate("G10_comparacion", True,
                "PSNR %.2f dB < %s: diferencia real cine vs no-cine"
                % (p, PSNR_UMBRAL))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cine", required=True, help="run id con A13 APPLIED")
    ap.add_argument("--nocine", required=True, help="run id con A13 DISABLED")
    a = ap.parse_args()

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    os.makedirs(OUT_BASE, exist_ok=True)

    print("=== E2E CIERRE 60s ===")
    res_cine = evaluar_run(a.cine, "cine")
    res_nocine = evaluar_run(a.nocine, "nocine")

    g9 = gate_regresion()
    g10 = gate_comparacion(res_cine, res_nocine)

    todos = (res_cine["gates"] + res_nocine["gates"] + [g9, g10])
    n_ok = sum(1 for g in todos if g["ok"])
    n_total = len(todos)
    aprobado = all(g["ok"] for g in todos)

    for res in (res_cine, res_nocine):
        print("\n-- run %s (%s) --" % (res["run_id"], res["modo"]))
        for g in res["gates"]:
            print("  [%s] %s: %s" % ("OK" if g["ok"] else "FAIL",
                                     g["gate"], g["detalle"]))
    print("\n-- global --")
    for g in (g9, g10):
        print("  [%s] %s: %s" % ("OK" if g["ok"] else "FAIL",
                                 g["gate"], g["detalle"]))

    informe = {
        "fecha": datetime.now().isoformat(),
        "runs": [res_cine, res_nocine],
        "globales": [g9, g10],
        "resumen": {"gates_ok": n_ok, "gates_total": n_total,
                    "aprobado": aprobado},
    }
    inf_path = os.path.join(OUT_BASE, "informe_%s.json" % ts)
    with open(inf_path, "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)

    # manifiesto SHA-256
    man_path = os.path.join(OUT_BASE, "MANIFIESTO_SHA256.txt")
    lineas = []
    for res in (res_cine, res_nocine):
        if res.get("sha256"):
            lineas.append("%s  %s  (%s)" % (res["sha256"],
                                            os.path.basename(res["video"]),
                                            res["run_id"]))
    with open(man_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")

    print("\nGATES: %d/%d OK -> %s" % (n_ok, n_total,
                                       "APROBADO" if aprobado else "RECHAZADO"))
    print("Informe: %s" % os.path.relpath(inf_path, ROOT))
    print("Manifiesto: %s" % os.path.relpath(man_path, ROOT))
    return 0 if aprobado else 1


if __name__ == "__main__":
    raise SystemExit(main())
