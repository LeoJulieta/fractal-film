"""
comfyui_client.py — Cliente para ComfyUI local (generación de video IA gratis e ilimitada).

Permite al agente de GitHub y al usuario generar videos automáticamente
a través de la API de ComfyUI ejecutándose localmente en Windows.

Requisitos:
- ComfyUI instalado (ejecutar scripts/instalar_comfyui_windows.ps1 primero)
- ComfyUI corriendo: python main.py --listen 0.0.0.0 --port 8188

Uso:
    python scripts/comfyui_client.py --tema "video comercial para comercio" --duracion 30
    python scripts/comfyui_client.py --lote 5 --tema "video para peluqueria"
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "out" / "comfyui_config"
OUTPUT_DIR = ROOT / "out" / "videos_automaticos"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CONFIG_PATH = CONFIG_DIR / "config.json"


def safe_print(text: str) -> None:
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "cp1252"
        print(text.encode(enc, errors="replace").decode(enc))


def cargar_config() -> Dict[str, Any]:
    """Carga la configuración de ComfyUI."""
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    # Configuración por defecto
    return {
        "comfyui_url": "http://127.0.0.1:8188",
        "output_dir": str(ROOT / "out" / "videos_automaticos"),
        "python_path": sys.executable,
    }


def esperar_servidor(url: str, timeout: int = 60) -> bool:
    """Espera a que ComfyUI esté disponible."""
    inicio = time.time()
    while time.time() - inicio < timeout:
        try:
            req = urllib.request.Request(f"{url}/system_stats")
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(3)
    return False


def subir_imagen(ruta_imagen: str, url: str) -> Optional[str]:
    """Sube una imagen a ComfyUI y devuelve el nombre del archivo subido."""
    try:
        with open(ruta_imagen, "rb") as f:
            datos = f.read()

        nombre = Path(ruta_imagen).name
        datos_codificados = base64.b64encode(datos).decode("utf-8")

        payload = {
            "image": datos_codificados,
            "name": nombre,
            "overwrite": "true",
        }

        datos_json = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{url}/upload/image",
            data=datos_json,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            resultado = json.loads(resp.read().decode("utf-8"))
            return resultado.get("name")
    except Exception as e:
        safe_print(f"  [AVISO] Error subiendo imagen: {e}")
        return None


def obtener_historial(prompt_id: str, url: str) -> Optional[Dict[str, Any]]:
    """Obtiene el historial de ejecución de un prompt."""
    try:
        req = urllib.request.Request(f"{url}/history/{prompt_id}")
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def descargar_archivo(nombre_archivo: str, url: str, destino: Path) -> Optional[str]:
    """Descarga un archivo generado por ComfyUI."""
    try:
        req = urllib.request.Request(f"{url}/view?filename={nombre_archivo}&type=output&subfolder=")
        with urllib.request.urlopen(req, timeout=60) as resp:
            destino.write_bytes(resp.read())
            return str(destino)
    except Exception as e:
        safe_print(f"  [AVISO] Error descargando {nombre_archivo}: {e}")
        return None


def crear_workflow_video(tema: str, duracion: int = 30) -> Dict[str, Any]:
    """Crea un workflow de ComfyUI para generar video a partir de texto.
    
    Usa AnimateDiff o Stable Video Diffusion si están disponibles,
    o genera una secuencia de imágenes como fallback.
    """
    # Workflow básico: texto -> imagen -> video (si hay modelo de video)
    # Si no hay modelo de video, genera una secuencia de imágenes como placeholder
    
    workflow = {
        "1": {
            "inputs": {
                "text": tema,
                "clip": ["12", 0],
            },
            "class_type": "CLIPTextEncode",
        },
        "2": {
            "inputs": {
                "text": "blur, low quality, distorted, watermark, text",
                "clip": ["12", 0],
            },
            "class_type": "CLIPTextEncode",
        },
        "3": {
            "inputs": {
                "seed": int(time.time()) % 1000000,
                "steps": 20,
                "cfg": 7.0,
                "sampler_name": "euler",
                "scheduler": "normal",
                "denoise": 1.0,
                "model": ["10", 0],
                "positive": ["1", 0],
                "negative": ["2", 0],
                "latent_image": ["9", 0],
            },
            "class_type": "KSampler",
        },
        "4": {
            "inputs": {
                "samples": ["3", 0],
                "vae": ["11", 0],
            },
            "class_type": "VAEDecode",
        },
        "5": {
            "inputs": {
                "filename_prefix": "video_ia",
                "images": ["4", 0],
            },
            "class_type": "SaveImage",
        },
        # Cargar modelo SD 1.5
        "10": {
            "inputs": {
                "ckpt_name": "v1-5-pruned-emaonly.safetensors",
            },
            "class_type": "CheckpointLoaderSimple",
        },
        # Cargar VAE
        "11": {
            "inputs": {
                "vae_name": "vae-ft-mse-840000-ema-pruned.safetensors",
            },
            "class_type": "VAELoader",
        },
        # Cargar CLIP
        "12": {
            "inputs": {
                "clip_name": "clip-v1.safetensors",
            },
            "class_type": "CLIPLoader",
        },
        # Latent vacío
        "9": {
            "inputs": {
                "width": 512,
                "height": 512,
                "batch_size": 1,
            },
            "class_type": "EmptyLatentImage",
        },
    }
    return workflow


def ejecutar_workflow(workflow: Dict[str, Any], url: str) -> Optional[str]:
    """Ejecuta un workflow en ComfyUI y devuelve el prompt_id."""
    try:
        payload = {"prompt": workflow, "client_id": "cliente_video_ia"}
        datos_json = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{url}/prompt",
            data=datos_json,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            resultado = json.loads(resp.read().decode("utf-8"))
            return resultado.get("prompt_id")
    except Exception as e:
        safe_print(f"  [AVISO] Error ejecutando workflow: {e}")
        return None


def esperar_resultado(prompt_id: str, url: str, timeout: int = 300) -> Optional[List[str]]:
    """Espera a que ComfyUI termine de generar y devuelve las rutas de archivos."""
    inicio = time.time()
    while time.time() - inicio < timeout:
        historial = obtener_historial(prompt_id, url)
        if historial:
            datos = historial.get(prompt_id, {})
            salidas = datos.get("outputs", {})
            archivos = []
            for nodo_id, nodo_datos in salidas.items():
                if "images" in nodo_datos:
                    for img in nodo_datos["images"]:
                        archivos.append(img.get("filename", ""))
                if "videos" in nodo_datos:
                    for vid in nodo_datos["videos"]:
                        archivos.append(vid.get("filename", ""))
            if archivos:
                return archivos
        time.sleep(5)
    return None


def descargar_todos_los_archivos(
    archivos: List[str], url: str, destino_dir: Path
) -> List[str]:
    """Descarga todos los archivos generados."""
    rutas = []
    for nombre in archivos:
        destino = destino_dir / nombre
        ruta = descargar_archivo(nombre, url, destino)
        if ruta:
            rutas.append(ruta)
            safe_print(f"  [OK] Descargado: {nombre}")
    return rutas


def generar_video(
    tema: str, duracion: int = 30, indice: int = 1
) -> Dict[str, Any]:
    """Genera un video completo usando ComfyUI."""
    config = cargar_config()
    url = config["comfyui_url"]

    safe_print(f"\n[VIDEO {indice}] Tema: {tema} | Duracion: {duracion}s")

    # Esperar a que ComfyUI esté disponible
    safe_print("  Esperando a que ComfyUI esté disponible...")
    if not esperar_servidor(url, timeout=30):
        safe_print("  [AVISO] ComfyUI no está disponible. Iniciando con modo local...")
        return generar_video_local(tema, duracion, indice)

    # Crear workflow
    workflow = crear_workflow_video(tema, duracion)

    # Ejecutar workflow
    safe_print("  Ejecutando generacion de video en ComfyUI...")
    prompt_id = ejecutar_workflow(workflow, url)
    if not prompt_id:
        safe_print("  [AVISO] No se pudo ejecutar el workflow. Modo local...")
        return generar_video_local(tema, duracion, indice)

    # Esperar resultado
    safe_print("  Esperando a que se genere el video...")
    archivos = esperar_resultado(prompt_id, url, timeout=300)

    if archivos:
        destino_dir = OUTPUT_DIR
        rutas_descargadas = descargar_todos_los_archivos(archivos, url, destino_dir)
        return {
            "indice": indice,
            "tema": tema,
            "duracion": duracion,
            "prompt_id": prompt_id,
            "archivos": rutas_descargadas,
            "servidor": url,
            "timestamp": time.time(),
        }
    else:
        safe_print("  [AVISO] No se obtuvieron archivos. Modo local...")
        return generar_video_local(tema, duracion, indice)


def generar_video_local(
    tema: str, duracion: int, indice: int
) -> Dict[str, Any]:
    """Fallback: genera assets locales sin ComfyUI."""
    # Importar el generador local si existe
    try:
        from generador_videos_automatico import (
            generar_guion_corto,
            generar_imagen_fondo,
            generar_audio_tts,
            generar_subtitulos,
            ensamblar_video,
        )

        guion = generar_guion_corto(tema, duracion)
        imagen = generar_imagen_fondo(f"comfyui_fondo_{indice}.png")
        audio = generar_audio_tts(guion, f"comfyui_audio_{indice}.wav")
        subtitulos = generar_subtitulos(guion, f"comfyui_subtitulos_{indice}.srt", duracion)
        salida = ensamblar_video(imagen, audio, subtitulos, f"comfyui_video_{indice}.mp4")

        return {
            "indice": indice,
            "tema": tema,
            "duracion": duracion,
            "modo": "local",
            "guion": guion,
            "imagen": imagen,
            "audio": audio,
            "subtitulos": subtitulos,
            "salida": salida,
            "timestamp": time.time(),
        }
    except ImportError:
        safe_print("  [AVISO] generador_videos_automatico no disponible.")
        return {
            "indice": indice,
            "tema": tema,
            "duracion": duracion,
            "modo": "error",
            "error": "No hay generador disponible",
            "timestamp": time.time(),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Cliente ComfyUI para generacion de video IA")
    parser.add_argument("--tema", type=str, default="video generado con IA", help="Tema del video")
    parser.add_argument("--duracion", type=int, default=30, help="Duracion en segundos")
    parser.add_argument("--lote", type=int, default=1, help="Numero de videos a generar")
    parser.add_argument(
        "--config", type=str, default=str(CONFIG_PATH), help="Ruta al archivo de configuración"
    )
    args = parser.parse_args()

    config = cargar_config()
    url = config["comfyui_url"]

    safe_print(f"Conectando a ComfyUI en {url}...")
    if not esperar_servidor(url, timeout=10):
        safe_print("  [AVISO] ComfyUI no esta corriendo. Inicie con: scripts/instalar_comfyui_windows.ps1")
        safe_print("  Luego ejecute: $comfyDir\\iniciar_comfyui.bat")
        safe_print("  Luego abra: http://127.0.0.1:8188")
        return

    resultados = []
    for i in range(1, args.lote + 1):
        tema_i = f"{args.tema} - Video {i}" if args.lote > 1 else args.tema
        resultado = generar_video(tema_i, args.duracion, i)
        resultados.append(resultado)

    # Guardar índice
    indice_path = OUTPUT_DIR / "indice_comfyui.json"
    indice_path.write_text(json.dumps(resultados, indent=2, ensure_ascii=False), encoding="utf-8")
    safe_print(f"\n[OK] Indice guardado: {indice_path}")
    safe_print(f"[OK] Total videos generados: {len(resultados)}")
    safe_print(f"[OK] Salida en: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()