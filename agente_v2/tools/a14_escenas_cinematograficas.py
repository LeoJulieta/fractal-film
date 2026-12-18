#!/usr/bin/env python3
"""
a14_escenas_cinematograficas.py - A14: Escenas cinematográficas de lujo para el orquestador.

Basado en recomendación de ChatGPT:
- Escenas más cinematográficas (profundidad, composición, atmósfera)
- Iluminación mejorada (contraste dramático, volumen, halos)
- Detalles de lujo (partículas doradas, brillos, texturas refinadas)
- Cámara más dramática (movimientos expresivos, ritmo)

Integración con a38_orquestador_shorts.py y a29_motor_render.py.

Costo USD 0. Local.
"""
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# Importar motor y orquestador
try:
    import a29_motor_render as MOTOR
except ImportError:
    MOTOR = None

try:
    import a38_orquestador_shorts as ORQ
except ImportError:
    ORQ = None


def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


# ============================================================================
# ESCENAS CINEMATOGRÁFICAS DE LUJO
# ============================================================================

ESCENAS_CINEMATOGRAGICAS = {
    "apertura_lujo": {
        "nombre": "Apertura de Lujo",
        "descripcion": "Reveal lento con partículas doradas y god rays",
        "camara": "push_in",
        "grado": "lujo",
        "textura": "halacion",
        "particulas": True,
        "iluminacion": "volumetrica",
        "duracion_seg": 3.0,
        "fade_in": 1.0,
        "fade_out": 0.5,
    },
    "escena_principal": {
        "nombre": "Escena Principal Cinematográfica",
        "descripcion": "Composición con profundidad y enfoque selectivo",
        "camara": "pan_der",
        "grado": "oro",
        "textura": "grano_fino",
        "particulas": False,
        "iluminacion": "suave",
        "duracion_seg": 4.0,
        "fade_in": 0.5,
        "fade_out": 0.5,
    },
    "detalle_lujo": {
        "nombre": "Detalle de Lujo",
        "descripcion": "Close-up con brillos y partículas sutiles",
        "camara": "zoom_punch",
        "grado": "platino",
        "textura": "brillo",
        "particulas": True,
        "iluminacion": "focal",
        "duracion_seg": 2.5,
        "fade_in": 0.3,
        "fade_out": 0.3,
    },
    "transicion_elegante": {
        "nombre": "Transición Elegante",
        "descripcion": "Cross-dissolve cinematográfico",
        "camara": "pull_out",
        "grado": "cinematico",
        "textura": "vineta_suave",
        "particulas": False,
        "iluminacion": "volumetrica",
        "duracion_seg": 1.5,
        "fade_in": 0.5,
        "fade_out": 0.5,
    },
    "cierre_lujo": {
        "nombre": "Cierre de Lujo",
        "descripcion": "Fade out elegante con partículas doradas",
        "camara": "bajar",
        "grado": "lujo",
        "textura": "halacion",
        "particulas": True,
        "iluminacion": "volumetrica",
        "duracion_seg": 2.0,
        "fade_in": 0.5,
        "fade_out": 1.5,
    },
}


# ============================================================================
# STORYBOARD CINEMATOGRÁFICO
# ============================================================================

def generar_storyboard_cinematografico(tema, duracion_total=30.0):
    """
    Genera un storyboard cinematográfico de lujo.
    """
    escenas = []
    
    # Calcular duración por escena
    num_escenas = 5  # apertura, principal, detalle, transicion, cierre
    dur_escena = duracion_total / num_escenas
    
    # Seleccionar escenas en orden
    orden_escenas = [
        "apertura_lujo",
        "escena_principal",
        "detalle_lujo",
        "transicion_elegante",
        "cierre_lujo",
    ]
    
    tiempo_actual = 0.0
    
    for escena_id in orden_escenas:
        escena_base = ESCENAS_CINEMATOGRAGICAS[escena_id].copy()
        escena_base["id"] = escena_id
        escena_base["tema"] = tema
        escena_base["inicio_seg"] = tiempo_actual
        escena_base["duracion_seg"] = dur_escena
        escena_base["fin_seg"] = tiempo_actual + dur_escena
        
        escenas.append(escena_base)
        tiempo_actual += dur_escena
    
    storyboard = {
        "tema": tema,
        "duracion_total": duracion_total,
        "num_escenas": len(escenas),
        "estilo": "cinematografico_lujo",
        "escenas": escenas,
        "timestamp": datetime.now().isoformat(),
    }
    
    return storyboard


# ============================================================================
# RENDER CINEMATOGRÁFICO
# ============================================================================

def render_escena_cinematografica(escena, motor_modulo, directorio_salida):
    """
    Renderiza una escena cinematográfica usando el motor.
    """
    if motor_modulo is None:
        print(safe("[A14] Motor no disponible"))
        return None
    
    escena_id = escena.get("id", "escena")
    directorio_escena = os.path.join(directorio_salida, escena_id)
    os.makedirs(directorio_escena, exist_ok=True)
    
    print(safe("[A14] Renderizando escena: %s" % escena.get("nombre", escena_id)))
    
    # Configurar render
    config = {
        "preset": "short_voz",
        "mundo": 1,  # mundo1 (neón futurista)
        "camara": escena.get("camara", "push_in"),
        "grado": escena.get("grado", "lujo"),
        "textura": escena.get("textura", "halacion"),
        "duracion_seg": escena.get("duracion_seg", 3.0),
        "resolucion": (1080, 1920),
        "fps": 30,
        "texto": escena.get("tema", ""),
    }
    
    # Renderizar
    try:
        ruta_video = motor_modulo.render(config, directorio_escena)
        if ruta_video and os.path.isfile(ruta_video):
            size = os.path.getsize(ruta_video)
            print(safe("[A14] OK: %s (%d bytes)" % (ruta_video, size)))
            return ruta_video
        else:
            print(safe("[A14] Render falló para %s" % escena_id))
            return None
    except Exception as e:
        print(safe("[A14] Error render %s: %s" % (escena_id, e)))
        return None


# ============================================================================
# ORQUESTADOR CINEMATOGRÁFICO
# ============================================================================

class OrquestadorCinematografico:
    def __init__(self):
        self.motor = MOTOR
        self.escenas = []
        self.resultado = None
    
    def ejecutar(self, tema, duracion_total=30.0, directorio_salida=None):
        """
        Ejecuta el pipeline cinematográfico completo.
        """
        if directorio_salida is None:
            directorio_salida = os.path.join(
                os.path.dirname(HERE), "out", "cinematografico"
            )
        os.makedirs(directorio_salida, exist_ok=True)
        
        print(safe("\n[A14] === PIPELINE CINEMATOGRÁFICO DE LUJO ==="))
        print(safe("[A14] Tema: %s" % tema))
        print(safe("[A14] Duración: %.1fs" % duracion_total))
        
        # 1. Generar storyboard
        print(safe("\n[A14] Paso 1: Generando storyboard..."))
        storyboard = generar_storyboard_cinematografico(tema, duracion_total)
        self.escenas = storyboard["escenas"]
        print(safe("[A14] %d escenas generadas" % len(self.escenas)))
        
        # 2. Renderizar cada escena
        print(safe("\n[A14] Paso 2: Renderizando escenas..."))
        videos_escena = []
        
        for escena in self.escenas:
            video = render_escena_cinematografica(
                escena, self.motor, directorio_salida
            )
            if video:
                videos_escena.append(video)
        
        print(safe("[A14] %d/%d escenas renderizadas" % (
            len(videos_escena), len(self.escenas))))
        
        # 3. Concatenar videos
        print(safe("\n[A14] Paso 3: Concatenando videos..."))
        video_final = self._concatenar_videos(
            videos_escena, directorio_salida
        )
        
        # 4. Aplicar mejoras cinematográficas
        if video_final and os.path.isfile(video_final):
            print(safe("\n[A14] Paso 4: Aplicando mejoras cinematográficas..."))
            video_mejorado = self._aplicar_mejoras(
                video_final, directorio_salida
            )
        else:
            video_mejorado = video_final
        
        # 5. Generar reporte
        print(safe("\n[A14] Paso 5: Generando reporte..."))
        self.resultado = {
            "tema": tema,
            "duracion_total": duracion_total,
            "num_escenas": len(self.escenas),
            "escenas_renderizadas": len(videos_escena),
            "video_final": video_mejorado,
            "storyboard": storyboard,
            "timestamp": datetime.now().isoformat(),
        }
        
        reporte = os.path.join(directorio_salida, "reporte_a14.json")
        with open(reporte, "w", encoding="utf-8") as f:
            json.dump(self.resultado, f, ensure_ascii=False, indent=2)
        
        print(safe("[A14] Reporte: %s" % reporte))
        
        # 6. Verificar
        if video_mejorado and os.path.isfile(video_mejorado):
            size = os.path.getsize(video_mejorado)
            print(safe("\n[A14] === COMPLETADO ==="))
            print(safe("[A14] Video final: %s" % video_mejorado))
            print(safe("[A14] Tamaño: %d bytes" % size))
            return True
        else:
            print(safe("\n[A14] === FALLÓ ==="))
            return False
    
    def _concatenar_videos(self, videos, directorio_salida):
        """
        Concatena múltiples videos en uno solo.
        """
        if not videos:
            return None
        
        if len(videos) == 1:
            return videos[0]
        
        # Crear archivo de concatenación
        lista_path = os.path.join(directorio_salida, "lista_concat.txt")
        with open(lista_path, "w", encoding="utf-8") as f:
            for video in videos:
                # Ruta relativa
                rel = os.path.relpath(video, directorio_salida)
                f.write("file '%s'\n" % rel.replace("\\", "/"))
        
        # Concatenar con ffmpeg
        video_final = os.path.join(directorio_salida, "video_concatenado.mp4")
        
        import shutil
        FFMPEG = shutil.which("ffmpeg") or shutil.which("ffmpeg.exe")
        
        if FFMPEG:
            cmd = [
                FFMPEG, "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", lista_path,
                "-c", "copy",
                video_final
            ]
            try:
                import subprocess
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                if r.returncode == 0:
                    print(safe("[A14] Concatenación OK: %s" % video_final))
                    return video_final
                else:
                    print(safe("[A14] Concatenación falló: %s" % r.stderr[-100:]))
                    return videos[0]  # Fallback: primer video
            except Exception as e:
                print(safe("[A14] Error concatenación: %s" % e))
                return videos[0]
        
        return videos[0]
    
    def _aplicar_mejoras(self, video_entrada, directorio_salida):
        """
        Aplica mejoras cinematográficas al video concatenado.
        """
        try:
            import a13_mejoras_cinematograficas as A13
            
            video_salida = os.path.join(directorio_salida, "video_cinematografico.mp4")
            
            ok = A13.aplicar_mejoras_cinematograficas(
                video_entrada, video_salida,
                grados_config="lujo",
                iluminacion=True,
                particulas=True,
                composicion=True,
                texturas=True
            )
            
            if ok and os.path.isfile(video_salida):
                return video_salida
            else:
                return video_entrada  # Fallback
        except Exception as e:
            print(safe("[A14] Error mejoras: %s" % e))
            return video_entrada


# ============================================================================
# CLI
# ============================================================================

if __name__ == "__main__":
    import argparse
    
    ap = argparse.ArgumentParser(description="A14: Escenas cinematográficas de lujo")
    ap.add_argument("--tema", help="Tema del video")
    ap.add_argument("--duracion", type=float, default=30.0, help="Duración total (segundos)")
    ap.add_argument("--salida", default=None, help="Directorio de salida")
    ap.add_argument("--test", action="store_true", help="Test rápido")
    
    args = ap.parse_args()
    
    if args.test:
        print(safe("[A14] TEST - Verificando estructura..."))
        print(safe("  Escenas definidas: %d" % len(ESCENAS_CINEMATOGRAGICAS)))
        sb = generar_storyboard_cinematografico("test", 30.0)
        print(safe("  Storyboard: %d escenas, %.1fs" % (sb["num_escenas"], sb["duracion_total"])))
        print(safe("[A14] TEST OK"))
    else:
        if not args.tema:
            print(safe("[ERROR] --tema es requerido (excepto en --test)"))
            sys.exit(1)
        orq = OrquestadorCinematografico()
        ok = orq.ejecutar(args.tema, args.duracion, args.salida)
        sys.exit(0 if ok else 1)
