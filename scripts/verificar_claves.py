"""
VERIFICADOR DE CREDENCIALES - Comprueba todas las claves de .env
==============================================================
Ejecutar DESPUES de pegar tus claves en .env:
    python scripts/verificar_claves.py

Comprueba:
  1. GROQ_API_KEY       -> prueba real contra API de Groq
  2. GEMINI_API_KEY     -> prueba real contra API de Gemini
  3. OPENROUTER_API_KEY -> prueba real contra OpenRouter (:free)
  4. NVIDIA_API_KEY     -> prueba real contra NVIDIA NIM
  5. BYBIT_API_KEY      -> prueba real contra Bybit (testnet o mainnet)
"""
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env():
    env = {}
    f = ROOT / ".env"
    if f.exists():
        for linea in f.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                k, v = linea.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def ok(msg):   print(f"  [OK] {msg}")
def fail(msg): print(f"  [FAIL] {msg}")
def skip(msg): print(f"  [SKIP] {msg}")


def test_groq(key):
    print("\n--- GROQ_API_KEY ---")
    if not key:
        skip("Sin clave. Obtener gratis en https://console.groq.com/keys")
        return False
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps({
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": "Di hola"}],
            "max_tokens": 10,
        }).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
        ok(f"Groq responde. Modelo: {d.get('model')}")
        return True
    except Exception as e:
        fail(f"Groq: {e}")
        return False


def test_gemini(key):
    print("\n--- GEMINI_API_KEY ---")
    if not key:
        skip("Sin clave. Obtener gratis en https://aistudio.google.com/apikey")
        return False
    url = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    req = urllib.request.Request(
        url,
        data=json.dumps({
            "model": "gemini-3.8-flash",
            "messages": [{"role": "user", "content": "Di hola"}],
            "max_tokens": 10,
        }).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
        txt = d["choices"][0]["message"]["content"]
        ok(f"Gemini responde: {txt[:40]}")
        return True
    except Exception as e:
        fail(f"Gemini: {e}")
        return False


def test_bybit(key, secret, testnet):
    print("\n--- BYBIT_API_KEY / SECRET ---")
    if not key or not secret:
        skip("Sin claves. En Bybit: API Management -> crear clave TRADE (sin Withdraw)")
        return False
    import hashlib, hmac, time, urllib.parse
    base = "https://api-testnet.bybit.com" if testnet else "https://api.bybit.com"
    ts = int(time.time() * 1000)
    recv = 5000
    qs = "accountType=UNIFIED"
    sign = hmac.new(secret.encode(),
                    f"{ts}{key}{recv}{qs}".encode(),
                    hashlib.sha256).hexdigest()
    req = urllib.request.Request(
        f"{base}/v5/account/wallet-balance?{qs}",
        headers={"X-BAPI-API-KEY": key, "X-BAPI-TIMESTAMP": str(ts),
                 "X-BAPI-RECV-WINDOW": str(recv), "X-BAPI-SIGN": sign},
    )
    modo = "TESTNET (practicar)" if testnet else "MAINNET (dinero real)"
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
        if d.get("retCode") == 0:
            ok(f"Bybit {modo} autentica correctamente.")
            return True
        fail(f"Bybit: {d.get('retMsg')} (code {d.get('retCode')})")
        return False
    except Exception as e:
        fail(f"Bybit: {e}")
        return False


def test_openrouter(key):
    print("\n--- OPENROUTER_API_KEY ---")
    if not key:
        skip("Sin clave. Obtener gratis en https://openrouter.ai/keys")
        return False
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps({
            "model": "liquid/lfm-3-1.7b:free",
            "messages": [{"role": "user", "content": "Di hola"}],
            "max_tokens": 10,
        }).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
        ok(f"OpenRouter responde. Modelo: {d.get('model')}")
        return True
    except Exception as e:
        fail(f"OpenRouter: {e}")
        return False


def test_nvidia(key):
    print("\n--- NVIDIA_API_KEY ---")
    if not key:
        skip("Sin clave. Obtener gratis en https://build.nvidia.com")
        return False
    req = urllib.request.Request(
        "https://integrate.api.nvidia.com/v1/chat/completions",
        data=json.dumps({
            "model": "nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b",
            "messages": [{"role": "user", "content": "Di hola"}],
            "max_tokens": 10,
        }).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
        ok(f"NVIDIA NIM responde. Modelo: {d.get('model')}")
        return True
    except Exception as e:
        fail(f"NVIDIA NIM: {e}")
        return False


def main():
    print("=" * 56)
    print("VERIFICADOR DE CREDENCIALES")
    print("=" * 56)
    env = load_env()
    resultados = {
        "groq": test_groq(env.get("GROQ_API_KEY", "")),
        "gemini": test_gemini(env.get("GEMINI_API_KEY", "")),
        "openrouter": test_openrouter(env.get("OPENROUTER_API_KEY", "")),
        "nvidia": test_nvidia(env.get("NVIDIA_API_KEY", "")),
        "bybit": test_bybit(env.get("BYBIT_API_KEY", ""),
                            env.get("BYBIT_API_SECRET", ""),
                            env.get("BYBIT_TESTNET", "true").lower() != "false"),
    }
    print("\n" + "=" * 56)
    n = sum(resultados.values())
    total = len(resultados)
    print(f"RESULTADO: {n}/{total} claves funcionando")
    if n == total:
        print("Todo listo para flujo completo de punta a punta.")
    elif n > 0:
        print("Configura las que falten en .env y vuelve a ejecutar.")
    else:
        print("Pega tus claves en .env (ver .env.example) y reintenta.")
    print("=" * 56)
    sys.exit(0 if n == total else 1)


if __name__ == "__main__":
    main()
