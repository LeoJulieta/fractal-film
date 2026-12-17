"""
Genera portada del producto digital con Pillow (gratis, local, sin APIs).
Ejecuta: python scripts\generar_portada_producto.py
"""
from PIL import Image, ImageDraw, ImageFont
import os

def generar_portada():
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), (15, 23, 42))  # azul oscuro profesional
    draw = ImageDraw.Draw(img)

    # Degradado sutil (banda superior)
    for y in range(0, H // 3):
        alpha = int(255 * (1 - y / (H // 3)))
        color = (0, 100, 200, alpha)
        draw.rectangle([0, y, W, y + 1], fill=color)

    # Texto principal
    try:
        font_titulo = ImageFont.truetype("arial.ttf", 72)
        font_sub = ImageFont.truetype("arial.ttf", 40)
        font_detalle = ImageFont.truetype("arial.ttf", 28)
    except Exception:
        font_titulo = ImageFont.load_default()
        font_sub = ImageFont.load_default()
        font_detalle = ImageFont.load_default()

    # Título
    draw.text((W // 2, H // 2 - 100), "CLIENTES SIN PUBLICIDAD",
              font=font_titulo, fill=(255, 255, 255), anchor="mm")

    # Subtítulo
    draw.text((W // 2, H // 2 + 10), "Método demo-first para comercios locales",
              font=font_sub, fill=(200, 220, 255), anchor="mm")

    # Detalle
    draw.text((W // 2, H // 2 + 70), "Pelquerías · Dentistas · Cafeterías · Pizzerías · Floristerías",
              font=font_detalle, fill=(180, 200, 230), anchor="mm")

    # CTA
    draw.text((W // 2, H // 2 + 140), "Guía completa + mockup + guiones WhatsApp",
              font=font_detalle, fill=(255, 215, 0), anchor="mm")

    # Línea decorativa
    draw.line([W // 4, H // 2 + 200, 3 * W // 4, H // 2 + 200],
              fill=(255, 215, 0), width=3)

    # Precio
    draw.text((W // 2, H // 2 + 250), "$10 USD",
              font=font_titulo, fill=(255, 255, 255), anchor="mm")

    # Guardar
    out_path = "out/producto_final_venta/portada.png"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "PNG")
    print(f"Portada generada: {out_path} ({os.path.getsize(out_path)} bytes)")

if __name__ == "__main__":
    generar_portada()
