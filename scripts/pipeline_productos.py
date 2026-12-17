"""
PIPELINE DE PRODUCTOS - De dolor a producto digital listo para vender
=====================================================================
Toma un dolor identificado por los agentes investigadores y genera
el producto digital correspondiente automaticamente.

Uso:
    python scripts/pipeline_productos.py --listar
    python scripts/pipeline_productos.py --dolor "freelancer no sabe fijar precios"
    python scripts/pipeline_productos.py --tipo plantilla-web --nombre "landing-restaurant"
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "productos"
OUT.mkdir(parents=True, exist_ok=True)
LOGS = ROOT / "logs"
LOGS.mkdir(exist_ok=True)

# Mapeo dolor -> tipo de producto mas adecuado
MAPEO_DOLOR = {
    "precio": "ebook-guia",
    "clientes": "contenido-blog-seo",
    "editar": "servicio-edicion",
    "traduc": "servicio-traduccion",
    "bug": "servicio-debugging",
    "automatiz": "servicio-automatizacion",
    "clip": "servicio-clipping",
    "thumbnail": "pack-graficos",
    "audio": "pack-audio",
    "subtitul": "servicio-traduccion",
    "plantilla": "plantilla-web",
    "notion": "plantilla-notion",
    "youtube": "contenido-youtube",
    "short": "contenido-short",
    "seo": "contenido-blog-seo",
    "workflow": "servicio-automatizacion",
    "debug": "servicio-debugging",
    "video": "servicio-edicion",
    "redes": "pack-graficos",
    "intro": "pack-audio",
}


def sugerir_producto(dolor: str) -> str:
    """Analiza un dolor y sugiere el tipo de producto mas adecuado."""
    dolor_lower = dolor.lower()
    for keyword, tipo in MAPEO_DOLOR.items():
        if keyword in dolor_lower:
            return tipo
    return "ebook-guia"  # fallback


def generar_producto(tipo: str, nombre: str, dolor: str = ""):
    """Genera un producto digital basico segun su tipo."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
    # Sanitizar nombre para Windows: quitar caracteres invalidos
    nombre_safe = "".join(
        c if c.isalnum() or c in "-_" else "-" for c in nombre
    ).strip("-")[:40] or "producto"
    producto_dir = OUT / f"{tipo}_{nombre_safe}_{timestamp}"
    producto_dir.mkdir(parents=True, exist_ok=True)

    resultado = {
        "tipo": tipo,
        "nombre": nombre,
        "dolor_resuelto": dolor,
        "fecha": datetime.now(timezone.utc).isoformat(),
        "archivos_generados": [],
        "estado": "generado",
    }

    if tipo == "plantilla-web":
        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{nombre}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Segoe UI', sans-serif; background: #0a0a0a; color: #fff; }}
        .hero {{ min-height: 100vh; display: flex; align-items: center; justify-content: center; text-align: center; }}
        .hero h1 {{ font-size: 3rem; margin-bottom: 1rem; }}
        .hero p {{ font-size: 1.2rem; color: #aaa; margin-bottom: 2rem; }}
        .btn {{ background: #0066ff; color: #fff; padding: 12px 32px; border-radius: 8px; text-decoration: none; font-weight: bold; }}
        .btn:hover {{ background: #0052cc; }}
    </style>
</head>
<body>
    <section class="hero">
        <div>
            <h1>{nombre}</h1>
            <p>Plantilla lista para personalizar</p>
            <a href="#" class="btn">Comenzar</a>
        </div>
    </section>
</body>
</html>"""
        f = producto_dir / "index.html"
        f.write_text(html, encoding="utf-8")
        resultado["archivos_generados"].append(str(f))

    elif tipo == "pack-graficos":
        try:
            from PIL import Image, ImageDraw, ImageFont
            # Banner 1200x630 (Facebook/LinkedIn)
            img = Image.new("RGB", (1200, 630), color=(10, 10, 30))
            draw = ImageDraw.Draw(img)
            draw.rectangle([50, 50, 1150, 580], outline=(0, 102, 255), width=4)
            try:
                font = ImageFont.truetype("arial.ttf", 48)
                font_small = ImageFont.truetype("arial.ttf", 24)
            except:
                font = ImageFont.load_default()
                font_small = font
            draw.text((600, 280), nombre.upper(), fill="white", font=font, anchor="mm")
            draw.text((600, 340), "Tu marca aqui", fill=(150, 150, 150), font=font_small, anchor="mm")
            f1 = producto_dir / "banner_1200x630.png"
            img.save(str(f1))
            resultado["archivos_generados"].append(str(f1))

            # Thumbnail 1280x720 (YouTube)
            img2 = Image.new("RGB", (1280, 720), color=(20, 5, 5))
            draw2 = ImageDraw.Draw(img2)
            draw2.rectangle([0, 0, 1280, 720], fill=(30, 10, 10))
            draw2.text((640, 360), nombre, fill="white", font=font, anchor="mm")
            f2 = producto_dir / "thumbnail_youtube.png"
            img2.save(str(f2))
            resultado["archivos_generados"].append(str(f2))
        except ImportError:
            resultado["estado"] = "parcial (Pillow no instalado)"

    elif tipo in ("servicio-traduccion", "servicio-debugging", "contenido-blog-seo"):
        # Generar brief/estructura del servicio
        brief = f"""# {tipo.replace('servicio-', '').replace('contenido-', '').title()} - {nombre}

## Dolor que resuelve
{dolor or 'No especificado'}

## Que incluye
- Entregable principal: ver catalogo_productos.py --tipo {tipo}
- Formato: digital
- Tiempo estimado: ver catalogo

## Checklist de entrega
- [ ] Recibir material del cliente
- [ ] Procesar
- [ ] Revisar calidad
- [ ] Entregar
- [ ] Pedir feedback/review

## Precio sugerido
Ver catalogo_productos.py --tipo {tipo}
"""
        f = producto_dir / "brief.md"
        f.write_text(brief, encoding="utf-8")
        resultado["archivos_generados"].append(str(f))

    elif tipo == "pack-audio":
        # Generar estructura de pack de audio (skeleton)
        readme = f"""# Pack de Audio - {nombre}

## Contenido del pack
- intro.wav (intro generada con TTS o sintesis)
- sfx/ (efectos de sonido)
- loops/ (loops musicales)

## Como usar
1. Copiar archivos a tu proyecto
2. Licencia: libre para uso comercial

## Dolor que resuelve
{dolor or 'No especificado'}
"""
        f = producto_dir / "README.md"
        f.write_text(readme, encoding="utf-8")
        resultado["archivos_generados"].append(str(f))

    else:
        # Generic: crear README con info
        readme = f"""# {nombre}

Tipo: {tipo}
Dolor: {dolor or 'No especificado'}

Generado automaticamente por pipeline_productos.py
"""
        f = producto_dir / "README.md"
        f.write_text(readme, encoding="utf-8")
        resultado["archivos_generados"].append(str(f))

    # Guardar metadata
    meta_file = producto_dir / "metadata.json"
    meta_file.write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8")

    return resultado


def main():
    ap = argparse.ArgumentParser(description="Pipeline de creacion de productos digitales")
    ap.add_argument("--listar", action="store_true", help="Listar tipos de producto")
    ap.add_argument("--dolor", type=str, help="Descripcion del dolor (sugiere tipo automaticamente)")
    ap.add_argument("--tipo", type=str, help="Tipo explicito de producto")
    ap.add_argument("--nombre", type=str, default="producto", help="Nombre del producto")
    a = ap.parse_args()

    if a.listar:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "catalogo_productos.py"), "--listar"])
        return

    if a.dolor:
        tipo = sugerir_producto(a.dolor)
        print(f"[DOLOR] \"{a.dolor}\"")
        print(f"[SUGERENCIA] Tipo: {tipo}")
        resultado = generar_producto(tipo, a.nombre, a.dolor)
    elif a.tipo:
        resultado = generar_producto(a.tipo, a.nombre)
    else:
        print("Usa --dolor, --tipo o --listar")
        return

    print(f"\n[RESULTADO] Estado: {resultado['estado']}")
    print(f"[ARCHIVOS]")
    for f in resultado["archivos_generados"]:
        print(f"  - {f}")

    # Log
    log_file = LOGS / "productos_generados.jsonl"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(resultado, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
