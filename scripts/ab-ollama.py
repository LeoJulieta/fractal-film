import json, time, urllib.request

def gen(prompt, num_thread, num_ctx=4096):
    body = json.dumps({
        "model": "coder-rapido", "prompt": prompt, "stream": False,
        "keep_alive": -1, "think": False,
        "options": {"num_thread": num_thread, "num_ctx": num_ctx},
    }).encode("utf-8")
    req = urllib.request.Request("http://localhost:11434/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode("utf-8"))

PROMPT = ("Escribe una funcion Python completa con docstring que devuelva los N primeros "
          "numeros primos, con validacion de entradas y un ejemplo de uso.")

def probar(num_thread, reps=2):
    tasas = []
    for _ in range(reps):
        d = gen(PROMPT, num_thread)
        ed = d.get("eval_duration", 0) / 1e9
        ec = d.get("eval_count", 0)
        if ed > 0:
            tasas.append(ec / ed)
    if tasas:
        print("  num_thread=%-3d -> generacion %.2f tok/s (n=%d tokens, reps=%d)"
              % (num_thread, sum(tasas)/len(tasas), d.get("eval_count", 0), reps), flush=True)
        return sum(tasas)/len(tasas)
    print("  num_thread=%-3d -> sin datos" % num_thread, flush=True)
    return 0

# pre-carga
gen("hola", 10)
print("== A/B num_thread (mismo prompt de codigo, generacion pura) ==", flush=True)
r10 = probar(10)
r16 = probar(16)
print("\nRESULTADO: %s" % (
    "16 hilos MEJOR (+%.0f%%)" % (((r16-r10)/r10)*100) if r16 > r10 else
    "10 hilos MEJOR (el actual ya es optimo)"), flush=True)

# liberar RAM
gen("", 10)
