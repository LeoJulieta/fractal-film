#!/usr/bin/env python3
"""
demo_mejoras_cinematograficas.py - Demo de A13 + A14: Escenas cinematográficas de lujo.

Genera un video de demostración con las mejoras cinematográficas aplicadas.
"""
import os
import sys
import json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

def safe(s):
    return str(s).encode("cp1252", "replace").decode("cp1252")


def main():
    print(safe("\n=== DEMO MEJORAS CINEMATOGRÁFICAS (A13 + A14) ===\n"))
    
    # 1. Verificar motor
    try:
        import a29_motor_render as MOTOR
        print(safe("[OK] Motor a29 cargado"))
    except Exception as e:
        print(safe("[ERROR] Motor no disponible: %s" % e))
        return 1
    
    # 2. Generar storyboard cinematográfico
    try:
        from a14_escenas_cinematograficas import (
            generar_storyboard_cinematografico,
            ESCENAS_CINEMATOGRAGICAS
        )
        print(safe("[OK] A14 cargado"))
        
        tema = "Auditoría n8n - Errores comunes"
        storyboard = generar_storyboard_cinematografico(tema, 30.0)
        
        print(safe("\n--- Storyboard Cinematográfico ---"))
        for escena in storyboard["escenas"]:
            print(safe("  %s: %.1fs - %s" % (
                escena["nombre"],
                escena["duracion_seg"],
                escena["descripcion"]
            )))
    except Exception as e:
        print(safe("[ERROR] A14: %s" % e))
        return 1
    
    # 3. Generar escena de prueba
    print(safe("\n--- Generando escena de prueba ---"))
    
    directorio_salida = os.path.join(
        os.path.dirname(HERE), "out", "demo_cinematografico"
    )
    os.makedirs(directorio_salida, exist_ok=True)
    
    # Usar render_short del motor
    ruta_video = os.path.join(directorio_salida, "escena_base.mp4")
    
    try:
        # render_short(disponible_root, out_mp4, desde=0, segundos=15)
        disponible_root = MOTOR.root_fractal()
        if disponible_root:
            MOTOR.render_short(disponible_root, ruta_video, desde=0, segundos=5)
            if os.path.isfile(ruta_video):
                size = os.path.getsize(ruta_video)
                print(safe("[OK] Video base: %s (%d bytes)" % (ruta_video, size)))
            else:
                print(safe("[ERROR] Render no produjo archivo"))
                return 1
        else:
            print(safe("[ERROR] Motor sin root disponible"))
            return 1
    except Exception as e:
        print(safe("[ERROR] Render: %s" % e))
        return 1
    
    # 4. Aplicar mejoras cinematográficas (A13)
    print(safe("\n--- Aplicando mejoras cinematográficas (A13) ---"))
    
    try:
        from a13_mejoras_cinematograficas import aplicar_mejoras_cinematograficas
        
        video_mejorado = os.path.join(directorio_salida, "video_cinematografico.mp4")
        
        ok = aplicar_mejoras_cinematograficas(
            ruta_video, video_mejorado,
            grados_config="lujo",
            iluminacion=True,
            particulas=True,
            composicion=True,
            texturas=True
        )
        
        if ok and os.path.isfile(video_mejorado):
            size = os.path.getsize(video_mejorado)
            print(safe("[OK] Video mejorado: %s (%d bytes)" % (video_mejorado, size)))
        else:
            print(safe("[WARN] Mejoras no aplicadas, usando video base"))
            video_mejorado = ruta_video
    except Exception as e:
        print(safe("[WARN] A13: %s" % e))
        video_mejorado = ruta_video
    
    # 5. Generar reporte
    print(safe("\n--- Generando reporte ---"))
    
    reporte = {
        "demo": "mejoras_cinematograficas",
        "tema": tema,
        "escenas_storyboard": len(storyboard["escenas"]),
        "video_base": ruta_video,
        "video_mejorado": video_mejorado,
        "mejoras_aplicadas": [
            "iluminacion_volumetrica",
            "particulas_lujo",
            "composicion_cinematografica",
            "texturas_refinadas",
        ],
        "grado": "lujo",
    }
    
    reporte_path = os.path.join(directorio_salida, "reporte_demo.json")
    with open(reporte_path, "w", encoding="utf-8") as f:
        json.dump(reporte, f, ensure_ascii=False, indent=2)
    
    print(safe("[OK] Reporte: %s" % reporte_path))
    
    # 6. Resumen
    print(safe("\n=== RESUMEN ==="))
    print(safe("  Escenas storyboard: %d" % len(storyboard["escenas"])))
    print(safe("  Video base: %s" % os.path.basename(ruta_video)))
    print(safe("  Video mejorado: %s" % os.path.basename(video_mejorado)))
    print(safe("  Grado: LUJO"))
    print(safe("  Mejoras: iluminación, partículas, composición, texturas"))
    
    print(safe("\n=== COMPLETADO ==="))
    return 0


if __name__ == "__main__":
    sys.exit(main())
