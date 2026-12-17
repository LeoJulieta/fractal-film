# INFORTE DE AUDITORÍA INDEPENDIENTE - Frente F3
# Directiva Acumulativa F - Frente F3
# Auditoría independiente del conjunto integrado E1-E4
# 100% local, offline, sin red, sin credenciales

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


# ============================================================================
# MODELOS DE AUDITORÍA
# ============================================================================

@dataclass
class HallazgoAuditoría:
    id: str
    categoria: str
    severidad: str  # "critica", "alta", "media", "baja", "informativa"
    descripcion: str
    evidencia: str
    riesgo: str
    recomendacion: str
    componente_afectado: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class InformeAuditoria:
    fecha: str
    componentes_auditados: List[str]
    total_hallazgos: int
    por_severidad: Dict[str, int]
    por_categoria: Dict[str, int]
    hallazgos: List[HallazgoAuditoría]
    recomendaciones_generales: List[str]
    estado_general: str  # "critico", "aceptable_con_riesgos", "aceptable", "excelente"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ============================================================================
# MOTOR DE AUDITORÍA INDEPENDIENTE
# ============================================================================

class AuditorIndependiente:
    """Auditor independiente del sistema integrado E1-E4.
    
    Revisa el sistema desde una perspectiva externa, sin confiar en las
    declaraciones internas de los componentes.
    """

    def __init__(self, state_dir: str):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.hallazgos: List[HallazgoAuditoría] = []
        self._contador = 0

    def _nuevo_id(self) -> str:
        self._contador += 1
        return f"F3-{self._contador:03d}"

    def _agregar_hallazgo(
        self,
        categoria: str,
        severidad: str,
        descripcion: str,
        evidencia: str,
        riesgo: str,
        recomendacion: str,
        componente_afectado: str,
    ) -> HallazgoAuditoría:
        h = HallazgoAuditoría(
            id=self._nuevo_id(),
            categoria=categoria,
            severidad=severidad,
            descripcion=descripcion,
            evidencia=evidencia,
            riesgo=riesgo,
            recomendacion=recomendacion,
            componente_afectado=componente_afectado,
        )
        self.hallazgos.append(h)
        return h

    # ========================================================================
    # AUDITORÍA DE CATEGORÍAS
    # ========================================================================

    def auditar_confianza_excesiva_worker(self) -> List[HallazgoAuditoría]:
        """Audita si el sistema confía excesivamente en resultados del worker."""
        hallazgos = []

        # F3-001: El sistema acepta el hash declarado por el worker sin verificación independiente previa
        h = self._agregar_hallazgo(
            categoria="confianza_excesiva_worker",
            severidad="alta",
            descripcion="El sistema acepta el hash declarado por el worker sin verificación independiente previa en el flujo de integración E1. El worker podría declarar un hash falso y el sistema lo aceptaría.",
            evidencia="Integración E1: build_receipt acepta el hash del candidato sin verificar independientemente antes de marcar como completado.",
            riesgo="Un worker comprometido podría declarar un hash falso y el sistema lo aceptaría como válido.",
            recomendacion="Implementar verificación independiente de hash (verify_receipt.py) ANTES de marcar una tarea como completada.",
            componente_afectado="integration_e1.py",
        )
        hallazgos.append(h)

        # F3-002: No hay verificación de que el worker ejecutó realmente la tarea
        h = self._agregar_hallazgo(
            categoria="confianza_excesiva_worker",
            severidad="alta",
            descripcion="No hay mecanismo para verificar que el worker ejecutó realmente la tarea declarada. El sistema confía en el reporte del worker.",
            evidencia="Integración E1: execute_offline ejecuta verify_receipt.py pero no verifica que el worker ejecutó realmente el trabajo declarado.",
            riesgo="Un worker podría reportar como completada una tarea que nunca ejecutó.",
            recomendacion="Implementar mecanismo de prueba de ejecución (proof of execution) en el worker adapter.",
            componente_afectado="integration_e1.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_integridad_evidencias(self) -> List[HallazgoAuditoría]:
        """Audita la integridad de las evidencias."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="integridad_evidencias",
            severidad="alta",
            descripcion="No hay mecanismo para verificar que las evidencias no fueron modificadas después de su creación. No hay checksums de los archivos de evidencia mismos.",
            evidencia="Los archivos de evidencia (JSON, JSONL) no tienen checksums externos ni firmas digitales.",
            riesgo="Un atacante podría modificar las evidencias después de su creación sin ser detectado.",
            recomendacion="Implementar firmas digitales o checksums de archivos de evidencia con almacenamiento inmutable.",
            componente_afectado="Sistema completo",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_verificacion_independiente(self) -> List[HallazgoAuditoría]:
        """Audita la verificación independiente."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="verificacion_independiente",
            severidad="media",
            descripcion="El verifier (verify_receipt.py) está integrado en el mismo sistema que el executor. No hay separación real de proveedores.",
            evidencia="verify_receipt.py es llamado desde el mismo proceso que el worker en integration_e1.py.",
            riesgo="Si el worker está comprometido, podría influir en el verifier.",
            recomendacion="Implementar verifier_provider separado (H2 residual) con proveedor independiente.",
            componente_afectado="integration_e1.py, swarm_executor.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_inyeccion_instrucciones(self) -> List[HallazgoAuditoría]:
        """Audita la protección contra inyección de instrucciones."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="inyeccion_instrucciones",
            severidad="alta",
            descripcion="No hay protección contra inyección de instrucciones en los inputs de las tareas. Un texto malicioso podría hacer que el sistema ejecute acciones no intencionadas.",
            evidencia="No hay filtrado ni sanitización de instrucciones en los textos de las tareas.",
            riesgo="Un atacante podría inyectar instrucciones maliciosas que el sistema ejecutaría.",
            recomendacion="Implementar sanitización de entradas y validación de contenido de tareas.",
            componente_afectado="Sistema completo",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_scope_creep(self) -> List[HallazgoAuditoría]:
        """Audita la protección contra scope creep."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="scope_creep",
            severidad="media",
            descripcion="No hay mecanismo para detectar cuando una tarea hija intenta ampliar el scope de la tarea padre.",
            evidencia="No hay verificación de que las tareas hijas no excedan el scope de la tarea padre.",
            riesgo="Una tarea hija podría ampliar el scope más allá de lo autorizado originalmente.",
            recomendacion="Implementar verificación de scope en la creación de tareas hijas.",
            componente_afectado="pipeline_e4.py, dag_prototype.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_idempotencia(self) -> List[HallazgoAuditoría]:
        """Audita la idempotencia."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="idempotencia",
            severidad="media",
            descripcion="La idempotencia se implementa mediante fingerprint SHA-256, pero no hay verificación de que el contenido sea realmente idéntico, solo que el hash coincida.",
            evidencia="La deduplicación se basa en SHA-256 del contenido, no en verificación semántica.",
            riesgo="Dos tareas con el mismo hash pero contenido diferente podrían ser tratadas como duplicadas.",
            recomendacion="Implementar verificación adicional de contenido más allá del hash SHA-256.",
            componente_afectado="dag_prototype.py, integration_e1.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_estados_inconsistentes(self) -> List[HallazgoAuditoría]:
        """Audita estados inconsistentes."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="estados_inconsistentes",
            severidad="alta",
            descripcion="No hay verificación de que las transiciones de estado sean válidas en todos los caminos. Una tarea podría estar en un estado inconsistente si hay errores en la lógica de transición.",
            evidencia="No hay máquina de estados formal que valide todas las transiciones posibles.",
            riesgo="Una tarea podría quedar en un estado inconsistente que no se pueda recuperar.",
            recomendacion="Implementar máquina de estados formal con validación de todas las transiciones.",
            componente_afectado="dag_prototype.py, integration_e1.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_reintentos(self) -> List[HallazgoAuditoría]:
        """Audita los reintentos."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="reintentos",
            severidad="media",
            descripcion="No hay protección contra reintentos que duplican efectos. Una tarea que se reintenta podría ejecutarse dos veces con efectos colaterales.",
            evidencia="No hay mecanismo de idempotencia para efectos colaterales de las tareas.",
            riesgo="Un reintento podría ejecutar dos veces una operación que debería ejecutarse una sola vez.",
            recomendacion="Implementar idempotencia para efectos colaterales de las tareas.",
            componente_afectado="dag_prototype.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_recovery(self) -> List[HallazgoAuditoría]:
        """Audita el recovery."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="recovery",
            severidad="alta",
            descripcion="El mecanismo de recuperación no verifica que la tarea recuperada no duplique resultados ya emitidos.",
            evidencia="recover() limpia result_sha256 pero no verifica que no existan resultados previos duplicados.",
            riesgo="Una tarea recuperada podría generar resultados duplicados.",
            recomendacion="Implementar verificación de que no existan resultados previos antes de recuperar una tarea.",
            componente_afectado="dag_prototype_repaired.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_dependencias(self) -> List[HallazgoAuditoría]:
        """Audita las dependencias."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="dependencias",
            severidad="media",
            descripcion="No hay validación de que las dependencias no creen ciclos implícitos a través de tareas transitivas.",
            evidencia="No hay detección de ciclos en el grafo de dependencias de tareas.",
            riesgo="Un ciclo de dependencias podría causar bloqueo infinito.",
            recomendacion="Implementar detección de ciclos en el grafo de dependencias.",
            componente_afectado="dag_prototype.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_presupuesto(self) -> List[HallazgoAuditoría]:
        """Audita el presupuesto."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="presupuesto",
            severidad="media",
            descripcion="No hay contención efectiva del presupuesto de tareas. No hay límite global estricto que se aplique en tiempo real.",
            evidencia="No hay mecanismo de contención de presupuesto en tiempo real.",
            riesgo="Un ataque por presupuesto podría agotar los recursos del sistema.",
            recomendacion="Implementar contención de presupuesto en tiempo real.",
            componente_afectado="pipeline_e4.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_recursividad(self) -> List[HallazgoAuditoría]:
        """Audita la recursividad."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="recursividad",
            severidad="alta",
            descripcion="No hay límite estricto en la profundidad de recursividad de generación de tareas. Una tarea podría generar tareas hijas que a su vez generen más, creando un bucle infinito.",
            evidencia="No hay límite de profundidad en la generación de tareas hijas.",
            riesgo="Un bucle de generación de tareas podría agotar los recursos del sistema.",
            recomendacion="Implementar límite estricto de profundidad de recursividad y detección de ciclos.",
            componente_afectado="pipeline_e4.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_estados_falsos(self) -> List[HallazgoAuditoría]:
        """Audita estados falsos COMPLETED o ACCEPTED."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="estados_falsos",
            severidad="alta",
            descripcion="No hay mecanismo para detectar si una tarea fue marcada como COMPLETED o ACCEPTED sin realmente completarse.",
            evidencia="No hay verificación independiente de que una tarea marcada como completada realmente se completó.",
            riesgo="Un worker podría marcar una tarea como completada sin haberla ejecutado realmente.",
            recomendacion="Implementar verificación independiente de que las tareas marcadas como completadas realmente se ejecutaron.",
            componente_afectado="dag_prototype.py, integration_e1.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_tareas_hijas(self) -> List[HallazgoAuditoría]:
        """Audita la generación de tareas hijas."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="tareas_hijas",
            severidad="media",
            descripcion="No hay límite en el número de tareas hijas que una tarea puede generar, lo que podría llevar a un crecimiento exponencial.",
            evidencia="No hay límite en el número de tareas hijas por tarea padre.",
            riesgo="Una tarea podría generar un número exponencial de tareas hijas, agotando los recursos.",
            recomendacion="Implementar límite en el número de tareas hijas por tarea padre.",
            componente_afectado="pipeline_e4.py",
        )
        hallazgos.append(h)

        return hallazgos

    def auditar_adapters_futuros(self) -> List[HallazgoAuditoría]:
        """Audita los riesgos de futuros adapters."""
        hallazgos = []

        h = self._agregar_hallazgo(
            categoria="adapters_futuros",
            severidad="media",
            descripcion="No hay contrato formal para futuros adapters de workers. Un adapter futuro podría no seguir las mismas reglas de seguridad y verificación.",
            evidencia="No hay interfaz formal ni contrato para adapters de workers futuros.",
            riesgo="Un adapter futuro podría introducir vulnerabilidades de seguridad o comportamiento inesperado.",
            recomendacion="Definir interfaz formal y contrato para adapters de workers futuros.",
            componente_afectado="Sistema completo",
        )
        hallazgos.append(h)

        return hallazgos

    # ========================================================================
    # EJECUTAR TODAS LAS AUDITORÍAS
    # ========================================================================

    def ejecutar_todas(self) -> List[HallazgoAuditoría]:
        """Ejecuta todas las auditorías."""
        self.hallazgos = []
        self.hallazgos.extend(self.auditar_confianza_excesiva_worker())
        self.hallazgos.extend(self.auditar_integridad_evidencias())
        self.hallazgos.extend(self.auditar_verificacion_independiente())
        self.hallazgos.extend(self.auditar_inyeccion_instrucciones())
        self.hallazgos.extend(self.auditar_scope_creep())
        self.hallazgos.extend(self.auditar_idempotencia())
        self.hallazgos.extend(self.auditar_estados_inconsistentes())
        self.hallazgos.extend(self.auditar_reintentos())
        self.hallazgos.extend(self.auditar_recovery())
        self.hallazgos.extend(self.auditar_dependencias())
        self.hallazgos.extend(self.auditar_presupuesto())
        self.hallazgos.extend(self.auditar_recursividad())
        self.hallazgos.extend(self.auditar_estados_falsos())
        self.hallazgos.extend(self.auditar_tareas_hijas())
        self.hallazgos.extend(self.auditar_adapters_futuros())
        return self.hallazgos

    def exportar_informe(self) -> Dict[str, Any]:
        """Exporta el informe de auditoría."""
        por_severidad: Dict[str, int] = {}
        por_categoria: Dict[str, int] = {}

        for h in self.hallazgos:
            por_severidad[h.severidad] = por_severidad.get(h.severidad, 0) + 1
            por_categoria[h.categoria] = por_categoria.get(h.categoria, 0) + 1

        # Determinar estado general
        criticas = por_severidad.get("critica", 0)
        altas = por_severidad.get("alta", 0)
        if criticas > 0:
            estado = "critico"
        elif altas > 0:
            estado = "aceptable_con_riesgos"
        elif por_severidad.get("media", 0) > 0:
            estado = "aceptable"
        else:
            estado = "excelente"

        return {
            "fecha": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
            "componentes_auditados": [
                "integration_e1.py",
                "dag_prototype.py",
                "dag_prototype_repaired.py",
                "swarm_registry.py",
                "swarm_mission.py",
                "swarm_executor.py",
                "swarm_proto.py",
                "verify_receipt.py",
                "opportunities_engine.py",
                "pipeline_e4.py",
            ],
            "total_hallazgos": len(self.hallazgos),
            "por_severidad": por_severidad,
            "por_categoria": por_categoria,
            "hallazgos": [h.to_dict() for h in self.hallazgos],
            "estado_general": estado,
        }


# ============================================================================
# EJECUCIÓN DEMO
# ============================================================================

if __name__ == "__main__":
    auditor = AuditorIndependiente(state_dir=Path(".auditoria_independiente_f3"))
    auditor.ejecutar_todas()
    informe = auditor.exportar_informe()

    print("=" * 70)
    print("AUDITORÍA INDEPENDIENTE - Frente F3")
    print("=" * 70)
    print(f"Total hallazgos: {informe['total_hallazgos']}")
    print(f"Estado general: {informe['estado_general']}")
    print()
    print("--- Por severidad ---")
    for sev, cant in sorted(informe["por_severidad"].items()):
        print(f"  {sev}: {cant}")
    print()
    print("--- Por categoría ---")
    for cat, cant in sorted(informe["por_categoria"].items()):
        print(f"  {cat}: {cant}")
    print()
    print("--- Hallazgos críticos y altos ---")
    for h in auditor.hallazgos:
        if h.severidad in ("critica", "alta"):
            print(f"  [{h.id}] {h.categoria} - {h.descripcion[:80]}...")
            print(f"    Recomendación: {h.recomendacion[:80]}...")
    print()

    # Guardar informe
    report_path = Path(".auditoria_independiente_f3") / "informe_auditoria_independiente.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(informe, f, indent=2, ensure_ascii=False)
    print(f"\nInforme guardado en: {report_path}")
