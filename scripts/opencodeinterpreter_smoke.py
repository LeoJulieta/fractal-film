# scripts/opencodeinterpreter_smoke.py
# Smoke test CPU de OpenCodeInterpreter para GitHub Actions (gratis: 2000 min/mes).
# Carga el modelo mas pequeno (DS-1.3B, ~5 GB RAM en fp32) y genera una vez.
# Costo $0. No requiere GPU ni token de Hugging Face (modelos publicos).
def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(2)
    nombre = "m-a-p/OpenCodeInterpreter-DS-1.3B"
    print("Descargando", nombre, "...")
    tok = AutoTokenizer.from_pretrained(nombre)
    mod = AutoModelForCausalLM.from_pretrained(nombre, torch_dtype=torch.float32)
    entrada = tok("Write a python function to reverse a string.", return_tensors="pt")
    salida = mod.generate(**entrada, max_new_tokens=40, do_sample=False)
    txt = tok.decode(salida[0], skip_special_tokens=True)
    assert len(txt) > 20, "generacion vacia"
    print("SMOKE_OK", nombre)
    print(txt[:300])


if __name__ == "__main__":
    main()
