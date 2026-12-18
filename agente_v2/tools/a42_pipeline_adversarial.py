#!/usr/bin/env python3
"""
a42_pipeline_adversarial.py - Pipeline adversarial Nemotron Champion + Qwen4 Challenger.
"""

import hashlib
import json
import os
import sys
import uuid
from datetime import datetime

import importlib.util as _ilu

# Ruta al directorio padre (agente_v2/)
HERE = os.path.dirname(os.path.abspath(__file__))
AGENTE_DIR = os.path.dirname(HERE)
OUT = os.path.join(AGENTE_DIR, "out", "pipeline_adversarial")
os.makedirs(OUT, exist_ok=True)

# Cargar llm_router
_sp = _ilu.spec_from_file_location("llm_router",
                                   os.path.join(AGENTE_DIR, "llm_router.py"))
LLM_ROUTER = _ilu.module_from_spec(_sp)
_sp.loader.exec_module(LLM_ROUTER)


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def sha256_texto(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


class ResultadoRol:
    def __init__(self, rol, contenido, score=None, hallazgos=None,
                 aprobado=False, iteracion=0):
        self.rol = rol
        self.contenido = contenido
        self.score = score
        self.hallazgos = hallazgos or []
        self.aprobado = aprobado
        self.iteracion = iteracion
        self.timestamp = datetime.now().isoformat()
        self.hash = sha256_texto(contenido)


class PipelineAdversarial:
    def __init__(self, max_iteraciones=3, umbral_aprobacion=75):
        self.max_iteraciones = max_iteraciones
        self.umbral_aprobacion = umbral_aprobacion
        self.historial = []

    def ejecutar(self, brief, tipo_tarea="guion", contexto=None):
        contexto = contexto or {}
        run_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]

        print(safe("[PIPELINE] %s - %s" % (run_id, brief[:80])))

        resultado_final = None
        iteraciones = []

        for i in range(1, self.max_iteraciones + 1):
            print(safe("  Iteracion %d/%d" % (i, self.max_iteraciones)))

            # Champion genera
            champion = self._campeon_generar(brief, tipo_tarea, contexto, i)
            print(safe("    Champion: %d chars" % len(champion.contenido)))

            # Challenger revisa
            challenger = self._challenger_revisar(brief, tipo_tarea, contexto,
                                                  champion.contenido, i)
            print(safe("    Challenger: score=%d, aprobado=%s"
                       % (challenger.score, challenger.aprobado)))

            if challenger.hallazgos:
                print(safe("    Hallazgos: %s" % "; ".join(challenger.hallazgos[:3])))

            iteraciones.append({
                "iteracion": i,
                "campeon_contenido": champion.contenido,
                "challenger_score": challenger.score,
                "challenger_aprobado": challenger.aprobado,
                "challenger_hallazgos": challenger.hallazgos,
            })

            if challenger.aprobado:
                print(safe("  APROBADO en iteracion %d" % i))
                resultado_final = {
                    "contenido_final": champion.contenido,
                    "score_final": challenger.score,
                    "iteraciones": i,
                    "aprobado": True,
                }
                break

            if i < self.max_iteraciones:
                brief = self._agregar_correcciones(brief, challenger.hallazgos)

        if resultado_final is None:
            print(safe("  SIN APROBACION despues de %d iteraciones" % self.max_iteraciones))
            resultado_final = {
                "contenido_final": iteraciones[-1]["campeon_contenido"] if iteraciones else "",
                "score_final": iteraciones[-1]["challenger_score"] if iteraciones else 0,
                "iteraciones": self.max_iteraciones,
                "aprobado": False,
            }

        resultado = {
            "run_id": run_id,
            "brief": brief,
            "tipo_tarea": tipo_tarea,
            "contexto": contexto,
            "resultado_final": resultado_final,
            "historial": iteraciones,
            "timestamp": datetime.now().isoformat(),
        }

        self._guardar(resultado)
        self.historial.append(resultado)

        print(safe("  COMPLETADO - Score: %d/100, Aprobado: %s"
                   % (resultado_final["score_final"], resultado_final["aprobado"])))

        return resultado

    def _campeon_generar(self, brief, tipo_tarea, contexto, iteracion):
        prompt = self._prompt_campeon(brief, tipo_tarea, contexto, iteracion)
        return self._llm_chat_campeon(prompt, iteracion)

    def _challenger_revisar(self, brief, tipo_tarea, contexto,
                            contenido_campeon, iteracion):
        prompt = self._prompt_challenger(brief, tipo_tarea, contexto,
                                         contenido_campeon, iteracion)
        return self._llm_chat_challenger(prompt, iteracion)

    def _llm_chat_campeon(self, prompt, iteracion):
        try:
            r = LLM_ROUTER.chat_campeon([
                {"role": "system", "content": self._sistema_campeon()},
                {"role": "user", "content": prompt},
            ], max_tokens=2000)
            if r["ok"]:
                return ResultadoRol("campeon", r["content"], iteracion=iteracion)
        except Exception as e:
            pass
        # Fallback: chat normal
        try:
            r2 = LLM_ROUTER.chat([
                {"role": "system", "content": self._sistema_campeon()},
                {"role": "user", "content": prompt},
            ], max_tokens=2000)
            if r2["ok"]:
                return ResultadoRol("campeon", r2["content"], iteracion=iteracion)
        except Exception as e:
            pass
        return ResultadoRol("campeon",
                            "ERROR: Nemotron no disponible",
                            iteracion=iteracion)

    def _llm_chat_challenger(self, prompt, iteracion):
        try:
            r = LLM_ROUTER.chat([
                {"role": "system", "content": self._sistema_challenger()},
                {"role": "user", "content": prompt},
            ], max_tokens=1500)
            if r["ok"]:
                return self._parsear_challenger(r["content"], iteracion)
        except Exception as e:
            pass
        return ResultadoRol("challenger",
                            "ERROR: Qwen4 no disponible",
                            score=0, hallazgos=["Error de conexion"],
                            aprobado=False, iteracion=iteracion)

    def _sistema_campeon(self):
        return ("Eres Nemotron 3 Ultra 550B, modelo CAMPEON. "
                "Genera contenido de alta calidad para videos cortos. "
                "Sé específico, detallado y profesional.")

    def _sistema_challenger(self):
        return ("Eres Qwen4 35B A3B, modelo CHALLENGER. Revisa CRÍTICAMENTE "
                "el contenido del Champion. Busca defectos, omisiones y problemas. "
                "Responde SOLO con: SCORE: <0-100>\nAPROBADO: <SÍ/NO>\nHALLAZGOS: <lista>")

    def _prompt_campeon(self, brief, tipo_tarea, contexto, iteracion):
        p = "Tema: %s\nTipo: %s\n" % (brief, tipo_tarea)
        if contexto:
            p += "Contexto: %s\n" % json.dumps(contexto, ensure_ascii=False)
        if iteracion > 1:
            p += "\nIteracion %d: Corrige los problemas previos.\n" % iteracion
        p += "\nGenera el contenido completo:"
        return p

    def _prompt_challenger(self, brief, tipo_tarea, contexto,
                           contenido_campeon, iteracion):
        p = "Tema: %s\nTipo: %s\n\nContenido a revisar:\n---\n%s\n---\n"
        p %= (brief, tipo_tarea, contenido_campeon)
        p += "Califica 0-100 y indica si apruebas o no."
        return p

    def _parsear_respuesta_challenger(self, contenido):
        score = 50
        hallazgos = []
        aprobado = False
        try:
            for linea in contenido.split("\n"):
                linea = linea.strip()
                if linea.upper().startswith("SCORE:"):
                    nums = "".join(c for c in linea.split(":", 1)[1] if c.isdigit())
                    if nums:
                        score = int(nums)
                elif linea.upper().startswith("APROBADO:"):
                    v = linea.split(":", 1)[1].strip().upper()
                    aprobado = v in ("SÍ", "SI", "TRUE", "YES", "APROBADO")
                elif linea.upper().startswith("HALLAZGOS:"):
                    h = linea.split(":", 1)[1].strip()
                    if h and h.lower() not in ("ninguno", "ninguna", "none", ""):
                        hallazgos = [x.strip() for x in h.split(";") if x.strip()]
        except Exception:
            pass
        return score, hallazgos, aprobado

    def _agregar_correcciones(self, brief, hallazgos):
        cond = "\n\nCORREGIR: " + "; ".join(hallazgos)
        return brief + cond

    def _guardar(self, resultado):
        ruta = os.path.join(OUT, "resultado_%s.json" % resultado["run_id"])
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(resultado, f, ensure_ascii=False, indent=2)


def ejecutar_pipeline_adversarial(brief, tipo_tarea="guion",
                                  contexto=None, max_iteraciones=3,
                                  umbral_aprobacion=75):
    pipeline = PipelineAdversarial(max_iteraciones=max_iteraciones,
                                   umbral_aprobacion=umbral_aprobacion)
    return pipeline.ejecutar(brief, tipo_tarea, contexto)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True)
    ap.add_argument("--tipo", default="guion")
    ap.add_argument("--max-iter", type=int, default=3)
    ap.add_argument("--umbral", type=int, default=75)
    a = ap.parse_args()

    r = ejecutar_pipeline_adversarial(a.brief, a.tipo,
                                      max_iteraciones=a.max_iter,
                                      umbral_aprobacion=a.umbral)
    print("\n=== RESULTADO ===")
    print("Score: %d/100 | Aprobado: %s | Iter: %d"
          % (r["resultado_final"]["score_final"],
             r["resultado_final"]["aprobado"],
             r["resultado_final"]["iteraciones"]))
    print("\nContenido:\n%s" % r["resultado_final"]["contenido_final"][:500])