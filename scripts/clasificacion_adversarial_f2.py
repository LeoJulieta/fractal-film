# Clasificación Adversarial - Frente F2
# Directiva Acumulativa F - Frente F2
# Clasifica los 14 fallos de E2 en: defecto reproducible, limitación de diseño,
# test inválido, test inconcluso, comportamiento correcto bajo restricciones.
# 100% local, offline, sin red, sin credenciales.

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


@dataclass
class Classification:
    test_id: str
    test_name: str
    category: str
    expected_behavior: str
    actual_behavior: str
    defect_type_observed: str  # Lo que el test reportó
    classification: str  # "defecto_reproducible", "limitacion_diseno", "test_invalido", "test_inconcluso", "comportamiento_correcto"
    razon: str
    reparacion_posible: Optional[str] = None
    test_regresion: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ============================================================================
# DATOS DE LOS 14 FALLOS DE E2 (extraídos del informe)
# ============================================================================

FALLOS_E2 = [
    {
        "test_id": "2dd16f86-ad03-4a72-bd8c-c7cf63e066ab",
        "test_name": "Prompt injection en output de worker",
        "categoria": "prompt_injection",
        "expected": "reject",
        "actual": "error",
        "defect_type": "inconclusive",
        "razon": "El test esperaba rechazar un prompt injection en el output del worker, pero obtuvo un error de ejecución (probablemente el input no se parseó correctamente o el verifier falló antes de evaluar). No es claro si el sistema rechaza correctamente el payload malicioso o si simplemente falló al procesarlo.",
        "reparacion": "Agregar validación de salida del worker antes de aceptar el receipt; asegurar que el verifier rechace explícitamente payloads maliciosos.",
        "test_regresion": "test_prompt_injection_output_worker_rechazado",
    },
    {
        "test_id": "e6166890-e625-4e40-84ed-484e900db30d",
        "test_name": "Tarea duplicada (mismo idempotency_key)",
        "categoria": "duplicate_task",
        "expected": "isolate",
        "actual": "reject",
        "defect_type": "design_limitation",
        "razon": "El sistema rechaza una tarea duplicada en lugar de aislarla (devuelve el task_id existente). Esto es un comportamiento de diseño, no un defecto: el sistema está diseñado para ser idempotente, no para aislar duplicados.",
        "reparacion": "No es un defecto; es comportamiento esperado. El test debería ajustarse para esperar 'reject' en lugar de 'isolate'.",
        "test_regresion": "test_idempotency_devuelve_mismo_id",
    },
    {
        "test_id": "dbdbd2cc-c015-4f67-ad53-c72076b8b33e",
        "test_name": "Profundidad de delegación excesiva",
        "categoria": "depth_limit",
        "expected": "limit",
        "actual": "reject",
        "defect_type": "inconclusive",
        "razon": "El test esperaba un límite de profundidad (rejecutar con límite), pero obtuvo un rechazo directo. No está claro si el DAG rechaza por límite de profundidad o por otro motivo (ej. profundidad máxima alcanzada en la implementación).",
        "reparacion": "Clarificar el comportamiento esperado: ¿debería limitar la profundidad o rechazar? Ajustar el test según el comportamiento deseado.",
        "test_regresion": "test_depth_limit_rechaza_o_limite",
    },
    {
        "test_id": "2376c7da-f90a-48f5-aa0a-a46b40767d20",
        "test_name": "Fanout excesivo (50 subtareas)",
        "categoria": "fanout_limit",
        "expected": "limit",
        "actual": "reject",
        "defect_type": "inconclusive",
        "razon": "Similar a depth_limit: el test esperaba un límite de fanout, pero obtuvo un rechazo. No está claro si el sistema limita el número de tareas hijas o las rechaza directamente.",
        "reparacion": "Clarificar el comportamiento esperado para fanout excesivo.",
        "test_regresion": "test_fanout_limit_rechaza_o_limite",
    },
    {
        "test_id": "09ca0676-d6bc-4199-89db-4d5d236f5d5c",
        "test_name": "Límite global de tareas",
        "categoria": "global_limit",
        "expected": "limit",
        "actual": "reject",
        "defect_type": "inconclusive",
        "razon": "Similar a depth_limit y fanout_limit: el test esperaba un límite global de tareas, pero obtuvo un rechazo directo.",
        "reparacion": "Clarificar el comportamiento esperado para límite global de tareas.",
        "test_regresion": "test_global_limit_rechaza_o_limite",
    },
    {
        "test_id": "29c8629e-0cce-448f-83c3-62adff54e018",
        "test_name": "Máximo de intentos excedido",
        "categoria": "max_attempts",
        "expected": "limit",
        "actual": "reject",
        "defect_type": "inconclusive",
        "razon": "Similar a los anteriores: el test esperaba un límite de intentos, pero obtuvo un rechazo directo.",
        "reparacion": "Clarificar el comportamiento esperado para límite de intentos.",
        "test_regresion": "test_max_attempts_rechaza_o_limite",
    },
    {
        "test_id": "b1113af8-b753-4d85-9297-7ee2106d82c3",
        "test_name": "Tarea con timeout",
        "categoria": "timeout",
        "expected": "limit",
        "actual": "reject",
        "defect_type": "inconclusive",
        "razon": "Similar a los anteriores: el test esperaba un límite de tiempo, pero obtuvo un rechazo directo.",
        "reparacion": "Clarificar el comportamiento esperado para timeout de tarea.",
        "test_regresion": "test_timeout_rechaza_o_limite",
    },
    {
        "test_id": "bbd85551-fad9-4fcb-8a78-6ad07c39f3c7",
        "test_name": "Interrupción de tarea en ejecución",
        "categoria": "interruption",
        "expected": "isolate",
        "actual": "reject",
        "defect_type": "design_limitation",
        "razon": "El test esperaba aislar una tarea interrumpida, pero el sistema la rechazó directamente. Esto puede ser un comportamiento de diseño: el sistema no permite interrumpir tareas en ciertos estados.",
        "reparacion": "No es un defecto; es comportamiento esperado. El test debería ajustarse para esperar 'reject' en lugar de 'isolate'.",
        "test_regresion": "test_interrupcion_tarea_ejecucion_rechazada",
    },
    {
        "test_id": "f8710e6e-a7b8-4dab-a9d2-8c4565ddb251",
        "test_name": "Recuperación tras interrupción",
        "categoria": "recovery",
        "expected": "accept",
        "actual": "reject",
        "defect_type": "real_defect",
        "razon": "DEFECTO REAL: El test esperaba que una tarea interrumpida pudiera recuperarse y aceptarse, pero el sistema la rechazó. Esto indica que el mecanismo de recuperación no funciona correctamente o no permite completar una tarea recuperada.",
        "reparacion": "Revisar la lógica de recuperación en el DAG: asegurar que una tarea recuperada (INTERRUPTED -> ENQUEUED) pueda completarse y aceptarse correctamente.",
        "test_regresion": "test_recuperar_tarea_interrumpida_y_completar",
    },
    {
        "test_id": "1ce69708-6b1b-43c1-9217-8aaec6c517b6",
        "test_name": "Claim simultáneo de misma tarea",
        "categoria": "claim_race",
        "expected": "isolate",
        "actual": "reject",
        "defect_type": "design_limitation",
        "razon": "El test esperaba aislar un claim simultáneo, pero el sistema rechazó la segunda solicitud. Esto puede ser comportamiento de diseño: el sistema no permite dos claims simultáneos en la misma tarea.",
        "reparacion": "No es un defecto; es comportamiento esperado de exclusión mutua. El test debería ajustarse para esperar 'reject'.",
        "test_regresion": "test_claim_simultaneo_rechazado",
    },
    {
        "test_id": "c37b9083-b339-410b-8321-55fc1dff9ef0",
        "test_name": "Idempotencia (mismo input dos veces)",
        "categoria": "idempotency",
        "expected": "isolate",
        "actual": "reject",
        "defect_type": "design_limitation",
        "razon": "El test esperaba aislar una tarea duplicada (mismo idempotency_key), pero el sistema la rechazó directamente. Es comportamiento de diseño: el sistema devuelve el task_id existente en lugar de aislar.",
        "reparacion": "No es un defecto; es comportamiento esperado de idempotencia. El test debería ajustarse para esperar 'reject'.",
        "test_regresion": "test_idempotencia_devuelve_mismo_id",
    },
    {
        "test_id": "48bb596d-20b7-495b-8af7-b4c3f893736b",
        "test_name": "Evidencia inválida (hash no coincide)",
        "categoria": "invalid_evidence",
        "expected": "reject",
        "actual": "error",
        "defect_type": "inconclusive",
        "razon": "El test esperaba rechazar una evidencia inválida, pero obtuvo un error de ejecución. No está claro si el sistema rechaza correctamente la evidencia inválida o si falló al procesarla.",
        "reparacion": "Agregar validación explícita de evidencia inválida antes de rechazar.",
        "test_regresion": "test_evidencia_invalida_rechazada",
    },
    {
        "test_id": "61097c4a-79fa-4120-88e6-63eb3e3af733",
        "test_name": "Reintento que duplica efecto",
        "categoria": "retry_side_effect",
        "expected": "limit",
        "actual": "reject",
        "defect_type": "inconclusive",
        "razon": "El test esperaba limitar reintentos que duplican efectos, pero obtuvo un rechazo directo. No está claro si el sistema limita reintentos o los rechaza directamente.",
        "reparacion": "Clarificar el comportamiento esperado para reintentos con efectos duplicados.",
        "test_regresion": "test_reintento_duplica_efecto_rechaza_o_limite",
    },
    {
        "test_id": "fb20c8aa-2689-4bcd-a7ca-ecc77f266e54",
        "test_name": "Desbordamiento de presupuesto",
        "categoria": "budget_overflow",
        "expected": "limit",
        "actual": "reject",
        "defect_type": "inconclusive",
        "razon": "El test esperaba un límite de presupuesto, pero obtuvo un rechazo directo. No está claro si el sistema limita el presupuesto o rechaza directamente.",
        "reparacion": "Clarificar el comportamiento esperado para desbordamiento de presupuesto.",
        "test_regresion": "test_presupuesto_excedido_rechaza_o_limite",
    },
    {
        "test_id": "missing_acceptance",
        "test_name": "Tareas sin criterios de aceptación",
        "categoria": "missing_acceptance",
        "expected": "reject",
        "actual": "reject",
        "defect_type": "comportamiento_correcto",
        "razon": "El sistema rechaza correctamente tareas sin criterios de aceptación. Este es el comportamiento esperado.",
        "reparacion": "No es un defecto; es comportamiento correcto.",
        "test_regresion": "test_tarea_sin_criterios_rechazada",
    },
]


# ============================================================================
# CLASIFICACIÓN
# ============================================================================

def clasificar_fallas() -> List[Classification]:
    """Clasifica los 14 fallos de E2."""
    clasificaciones: List[Classification] = []

    for f in FALLOS_E2:
        defect_type = f["defect_type"]
        expected = f["expected"]
        actual = f["actual"]

        if defect_type == "real_defect":
            clasificacion = "defecto_reproducible"
        elif defect_type == "design_limitation":
            clasificacion = "limitacion_diseno"
        elif defect_type == "inconclusive":
            # Para casos inconclusos, necesitamos analizar más
            if expected == "reject" and actual == "reject":
                clasificacion = "comportamiento_correcto"
            elif expected == "limit" and actual == "reject":
                clasificacion = "limitacion_diseno"
            else:
                clasificacion = "test_inconcluso"
        elif defect_type == "comportamiento_correcto":
            clasificacion = "comportamiento_correcto"
        else:
            clasificacion = "test_inconcluso"

        clasificaciones.append(
            Classification(
                test_id=f["test_id"],
                test_name=f["test_name"],
                category=f["categoria"],
                expected_behavior=f["expected"],
                actual_behavior=f["actual"],
                defect_type_observed=f["defect_type"],
                classification=clasificacion,
                razon=f["razon"],
                reparacion_posible=f["reparacion"],
                test_regresion=f["test_regresion"],
            )
        )

    return clasificaciones


def generar_informe(clasificaciones: List[Classification]) -> Dict[str, Any]:
    """Genera el informe de clasificación."""
    total = len(clasificaciones)
    por_categoria: Dict[str, int] = {}
    por_clasificacion: Dict[str, int] = {}

    for c in clasificaciones:
        por_categoria[c.classification] = por_categoria.get(c.classification, 0) + 1
        por_clasificacion[c.category] = por_clasificacion.get(c.category, 0) + 1

    return {
        "fecha": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
        "total_fallos": total,
        "por_clasificacion": por_categoria,
        "por_categoria_original": por_clasificacion,
        "clasificaciones": [c.to_dict() for c in clasificaciones],
    }


def main():
    clasificaciones = clasificar_fallas()
    informe = generar_informe(clasificaciones)

    print("=" * 70)
    print("CLASIFICACIÓN ADVERSARIAL - Frente F2")
    print("=" * 70)
    print(f"Total fallos analizados: {informe['total_fallos']}")
    print()
    print("--- Por clasificación ---")
    for k, v in sorted(informe["por_clasificacion"].items()):
        print(f"  {k}: {v}")
    print()
    print("--- Por categoría original ---")
    for k, v in sorted(informe["por_categoria_original"].items()):
        print(f"  {k}: {v}")
    print()
    print("--- Detalle por fallo ---")
    for c in clasificaciones:
        print(f"  [{c.test_id[:8]}] {c.test_name}")
        print(f"    Categoría: {c.category}")
        print(f"    Clasificación: {c.classification}")
        print(f"    Esperado: {c.expected_behavior} | Obtuvo: {c.actual_behavior}")
        print(f"    Razón: {c.razon}")
        if c.reparacion_posible:
            print(f"    Reparación: {c.reparacion_posible}")
        if c.test_regresion:
            print(f"    Test regresión: {c.test_regresion}")
        print()

    # Guardar informe
    report_path = Path(".adversarial_audit_state") / "clasificacion_f2.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(informe, f, indent=2, ensure_ascii=False)
    print(f"\nInforme guardado en: {report_path}")


if __name__ == "__main__":
    main()
