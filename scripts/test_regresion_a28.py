# -*- coding: utf-8 -*-
"""Test de regresion rapido para a28_editor_interactivo.py (E63, mejora [alta]).
Solo lectura: compila el modulo y verifica campos/presets/facultades esperados.
Uso: python scripts\test_regresion_a28.py  -> exit 0 si todo PASS, 1 si algo falla.
"""
import os, re, sys, py_compile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A28 = os.path.join(BASE, "agente_v2", "tools", "a28_editor_interactivo.py")
A29 = os.path.join(BASE, "agente_v2", "tools", "a29_motor_render.py")

results = []

def check(name, ok, detail=""):
    results.append((name, ok, detail))

# 1. Archivos existen
check("a28 existe", os.path.isfile(A28))
check("a29 existe", os.path.isfile(A29))
if not os.path.isfile(A28):
    for n, ok, d in results:
        print(("PASS" if ok else "FAIL"), n, d)
    sys.exit(1)

# 2. Compilan
try:
    py_compile.compile(A28, doraise=True)
    check("a28 compila", True)
except Exception as e:
    check("a28 compila", False, str(e)[:80])
try:
    py_compile.compile(A29, doraise=True)
    check("a29 compila", True)
except Exception as e:
    check("a29 compila", False, str(e)[:80])

src = open(A28, encoding="utf-8").read()

# 3. Campos de UI Esperados (E47-E50)
for campo in ["brief", "archivo", "pt_f", "pt_m", "short_voz", "largo_voz",
              "mundo", "camara", "rampa", "grado", "textura"]:
    check("campo/preset %s" % campo, campo in src)

# 4. Facultades E52/E53 delegadas al motor
for fac in ["push", "lujo", "letterbox"]:
    check("facultad mencionada: %s" % fac, fac in src or fac in open(A29, encoding="utf-8").read())

# 5. Endpoint local (UI web)
check("servidor 127.0.0.1", "127.0.0.1" in src or "localhost" in src)

# 6. No hay llamadas a APIs de pago (regla 1)
pago = re.findall(r"(api\.openai\.com|api\.anthropic\.com|stability\.ai|api\.higgsfield)", src)
check("sin APIs de pago", not pago, str(pago)[:80])

npass = sum(1 for _, ok, _ in results if ok)
for n, ok, d in results:
    print(("PASS" if ok else "FAIL"), n, d)
print("=== RESULTADO: %d PASS, %d FAIL ===" % (npass, len(results) - npass))
sys.exit(0 if npass == len(results) else 1)
