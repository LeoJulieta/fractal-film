# scripts/delegar_oci.py
# Delega una tarea al backend OpenCodeInterpreter en Kaggle (GPU gratis del usuario)
# para NO consumir los tokens del modelo actual. Regla del usuario 2026-12-03:
# "usar sus recursos/tokens en paralelo o posterior a agotar los limites diarios".
#
# Uso:
#   python scripts\delegar_oci.py --tarea "Escribe 3 titulos CTR para un short"
#   python scripts\delegar_oci.py --tarea "..." --out out\oci_respuesta.json
#
# Lee out/oci_endpoint.json con {"endpoint": "https://.../v1", "token": "..."}
# que escribe la automatizacion de integracion cuando el kernel imprime el marcador.
import argparse
import json
import os
import sys
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
ENDPOINT_FILE = os.path.join(RAIZ, "out", "oci_endpoint.json")


def cargar_endpoint():
    if not os.path.exists(ENDPOINT_FILE):
        print("SIN_ENDPOINT: falta out/oci_endpoint.json (kernel Kaggle aun no listo).")
        sys.exit(2)
    with open(ENDPOINT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["endpoint"].rstrip("/"), data["token"]


def main():
    ap = argparse.ArgumentParser(description="Delegar tarea al OpenCodeInterpreter de Kaggle")
    ap.add_argument("--tarea", required=True, help="Instruccion para el modelo delegado")
    ap.add_argument("--max-tokens", type=int, default=700)
    ap.add_argument("--out", default=None, help="Archivo JSON donde guardar la respuesta")
    args = ap.parse_args()

    base, token = cargar_endpoint()
    cuerpo = json.dumps({
        "model": "opencodeinterpreter",
        "messages": [{"role": "user", "content": args.tarea}],
        "max_tokens": args.max_tokens,
    }).encode("utf-8")
    req = urllib.request.Request(
        base + "/chat/completions",
        data=cuerpo,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
    )
    print("DELEGANDO a OCI Kaggle (tokens gratis del usuario, no los mios)...")
    resp = urllib.request.urlopen(req, timeout=180).read().decode("utf-8")
    data = json.loads(resp)
    texto = data["choices"][0]["message"]["content"]
    print("RESPUESTA_OCI:")
    print(texto)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"tarea": args.tarea, "respuesta": texto, "modelo": data.get("model")},
                      f, ensure_ascii=False, indent=2)
        print("Guardada en", args.out)


if __name__ == "__main__":
    main()
