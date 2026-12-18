# -*- coding: utf-8 -*-
"""
a43_verificar_providers.py - Prueba HTTP de proveedores gratuitos con claves propias.
No imprime claves (solo prefijo). Costo USD 0, solo lectura, sin cuentas nuevas.
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE = r"C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film"
KEYS = os.path.join(BASE, ".keys")


def leer_clave(nombre):
    p = os.path.join(KEYS, nombre + ".key")
    if os.path.isfile(p):
        return open(p, encoding="utf-8").read().strip()
    return None


def post_chat(url, key, model, prompt="Responde solo OK", timeout=90):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 40,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    if key:
        req.add_header("Authorization", "Bearer " + key)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
            return True, data.get("choices", [{}])[0].get("message", {}).get("content", "")[:80]
    except urllib.error.HTTPError as e:
        return False, "HTTP %s: %s" % (e.code, e.read()[:200].decode("utf-8", "replace"))
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, str(e)[:200])


def prueba(nombre, url, clave, modelo, notas=""):
    ok, msg = post_chat(url, clave, modelo)
    print("[%s] %-45s modelo=%-42s %s" % (
        "PASS" if ok else "FAIL", nombre, modelo, (":: " + safe(msg)) if ok else ":: " + safe(msg)))
    return ok


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def prueba_cloudflare(token, account_id, modelo, prompt="Responde solo OK"):
    """Workers AI REST v4: POST /accounts/{acct}/ai/run/{model} con Bearer del token."""
    url = "https://api.cloudflare.com/client/v4/accounts/%s/ai/run/%s" % (account_id, modelo)
    body = json.dumps({"prompt": prompt, "max_tokens": 40}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
            if data.get("success"):
                return True, str(data.get("result", {}))[:120]
            return False, safe(str(data.get("errors", []))[:200])
    except urllib.error.HTTPError as e:
        return False, "HTTP %s: %s" % (e.code, e.read()[:200].decode("utf-8", "replace"))
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, str(e)[:200])


def main():
    print("== a43: proveedores gratis con claves propias (dic-2026) ==")
    resultados = []

    # 1. SambaNova (key en .keys/sambanova.key)
    kn = leer_clave("sambanova")
    if kn:
        for m in ["Meta-Llama-3.3-70B-Instruct", "DeepSeek-R1-Distill-Llama-70B",
                  "Qwen2.5-72B-Instruct", "Llama-3.3-70B-Instruct"]:
            ok = prueba("SambaNova",
                        "https://api.sambanova.ai/v1/chat/completions", kn, m)
            resultados.append(("sambanova", m, ok))
    else:
        print("[SKIP] SambaNova: sin clave en .keys/")

    # 2. Cloudflare: buscar account ID con el token existente
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not tok:
        # leer de .env
        env = open(os.path.join(BASE, ".env"), encoding="utf-8", errors="replace").read()
        import re
        m = re.search(r"^\s*CLOUDFLARE_API_TOKEN\s*=\s*(.*)$", env, re.M)
        tok = m.group(1).strip().strip('"').strip("'") if m else ""
    if tok:
        try:
            req = urllib.request.Request(
                "https://api.cloudflare.com/client/v4/accounts?per_page=5",
                headers={"Authorization": "Bearer " + tok})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
            accts = data.get("result", [])
            print("[PASS] Cloudflare API: token valido, %d cuenta(s)" % len(accts))
            for a in accts[:3]:
                print("   account_id=%s name=%s" % (a.get("id"), a.get("name")))
            # Probar Workers AI con la primera cuenta
            if accts:
                acc = accts[0]["id"]
                for m in ["@hf/meta-llama/Llama-3.3-70B-Instruct",
                          "@qwen/qwen3-30b-a3b-instruct-2507"]:
                    ok, msg = prueba_cloudflare(tok, acc, m)
                    print("[%s] Cloudflare Workers AI %-55s %s" % (
                        "PASS" if ok else "FAIL", m, safe(msg)[:150]))
                    resultados.append(("cloudflare", m, ok))
        except urllib.error.HTTPError as e:
            print("[FAIL] Cloudflare API: HTTP %s: %s" % (
                e.code, e.read()[:200].decode("utf-8", "replace")))
        except Exception as e:
            print("[FAIL] Cloudflare API: %s: %s" % (type(e).__name__, str(e)[:200]))
    else:
        print("[SKIP] Cloudflare: sin CLOUDFLARE_API_TOKEN")

    # 3. OpenAI-compatible con OpenRouter/NVIDIA ya conocidos (sanidad)
    for nombre, archivo, url, modelos in [
        ("OpenRouter", "openrouter", "https://openrouter.ai/api/v1/chat/completions",
         ["openai/gpt-oss-120b"]),
        ("NVIDIA", "nvidia", "https://integrate.api.nvidia.com/v1/chat/completions",
         ["meta/llama-3.3-70b-instruct", "qwen/qwen3-30b-a3b"]),
    ]:
        k = leer_clave(archivo)
        if k:
            for m in modelos:
                ok = prueba(nombre, url, k, m)
                resultados.append((nombre.lower(), m, ok))
        else:
            print("[SKIP] %s: sin clave" % nombre)

    print("\n== RESUMEN ==")
    okc = sum(1 for _, _, ok in resultados if ok)
    print("PASS: %d/%d pruebas" % (okc, len(resultados)))
    with open(os.path.join(BASE, "out", "a43_pruebas_proveedores.json"), "w", encoding="utf-8") as f:
        json.dump([{"proveedor": p, "modelo": m, "pass": ok} for p, m, ok in resultados],
                  f, ensure_ascii=False, indent=2)
    return 0 if okc > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
