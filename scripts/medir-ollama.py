import json, time, urllib.request

def post(path, payload):
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request("http://localhost:11434" + path, data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode("utf-8"))

# 1) Pre-carga y MANTIENE el modelo (keep_alive -1 = no descargar)
post("/api/generate", {"model": "coder-rapido", "prompt": "hola", "stream": False,
                       "keep_alive": -1, "think": False})
print("modelo pre-cargado y residente (keep_alive=-1)")

def medir(prompt, repeticiones=2):
    tasas_gen, tasas_pe, tiempos = [], [], []
    for i in range(repeticiones):
        t0 = time.time()
        d = post("/api/generate", {"model": "coder-rapido", "prompt": prompt,
                                   "stream": False, "keep_alive": -1, "think": False})
        dt = time.time() - t0
        tiempos.append(dt)
        ed = d.get("eval_duration", 0) / 1e9   # seg de generacion pura
        pd = d.get("prompt_eval_duration", 0) / 1e9
        ec = d.get("eval_count", 0)
        pc = d.get("prompt_eval_count", 0)
        if ed > 0:
            tasas_gen.append(ec / ed)
        if pd > 0:
            tasas_pe.append(pc / pd)
    if tasas_gen:
        print("  generacion pura : media %.1f tok/s (min %.1f / max %.1f)"
              % (sum(tasas_gen)/len(tasas_gen), min(tasas_gen), max(tasas_gen)))
    if tasas_pe:
        print("  prompt (eval)   : media %.1f tok/s" % (sum(tasas_pe)/len(tasas_pe)))
    print("  wall-clock       : media %.1f s/respuesta" % (sum(tiempos)/len(tiempos)))

print("\n== PROMPT CORTO ==")
medir("Di solo: OK")

print("\n== CODIGO (respuesta larga) ==")
medir("Escribe una funcion Python completa con docstring que devuelva los N primeros "
      "numeros primos, con validacion de entradas y un ejemplo de uso.")

# Liberar al terminar para no dejar RAM clavada
post("/api/generate", {"model": "coder-rapido", "prompt": "", "stream": False, "keep_alive": 0})
print("\nmodelo descargado (keep_alive=0) para liberar RAM")
