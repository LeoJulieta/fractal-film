# OPORTUNIDADES DE EJECUCIÓN REAL - Informe Frente D
# Directiva CONTINUACION_BRIDGE_OUTPUTS_REALES_2026-11-30
# Basado en scouts previos (Fase L, SCOUT_EXTERNO.md, SCOUT_AMPLIADO.md) y evidencias de runs previos.
# 100% local, sin red, sin credenciales, sin duplicar scouting.

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


# ============================================================================
# MODELO DE OPORTUNIDAD
# ============================================================================

@dataclass
class Opportunity:
    id: str
    name: str
    category: str  # compute, gpu, storage, verification, orchestration
    priority: int  # 1 = más alta, 5 = más baja
    evidence_available: bool  # ¿Ya hay evidencia de ejecución exitosa?
    requires_credentials: bool
    requires_phone_verification: bool
    estimated_monthly_capacity: str
    cost: str  # siempre "gratis" por regla 1
    blockers: List[str]
    next_steps: List[str]
    artifacts_producible: List[str]
    status: str  # "ready", "blocked", "deprecated", "candidate"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ============================================================================
# INVENTARIO DE OPORTUNIDADES (basado en scouts previos, sin duplicar)
# ============================================================================

OPPORTUNITIES: List[Opportunity] = [
    Opportunity(
        id="OPP-001",
        name="GitHub Actions (repositorio público) como worker de CPU",
        category="compute",
        priority=1,
        evidence_available=True,
        requires_credentials=False,
        requires_phone_verification=False,
        estimated_monthly_capacity="Ilimitado (runners estándar, 2-core, 8 GB RAM)",
        cost="$0 (gratis en repositorios públicos)",
        blockers=[
            "Push a GitHub no autorizado actualmente (Fase I lo prohíbe)",
            "Requiere repositorio público (LeoJulieta/fractal-film ya existe)",
        ],
        next_steps=[
            "Autorizar push para subir workflow .github/workflows/pilot.yml",
            "Ejecutar piloto sintético (ver scripts/PILOTO_SINTETICO_PREPARADO_ADAPTER_GITHUB_ACTIONS.md)",
            "Integrar con verify_receipt.py como verificación independiente",
        ],
        artifacts_producible=[
            "film.mp4 (ya verificado: h264 1920x1080@30fps, audio AAC, 45.013s, 2.59MB)",
            "receipts de verificación de integridad",
            "logs de workflow como evidencia",
        ],
        status="ready_pending_push",
    ),
    Opportunity(
        id="OPP-002",
        name="Kaggle Notebooks (GPU T4 x2) como worker secundario de GPU",
        category="gpu",
        priority=2,
        evidence_available=True,
        requires_credentials=True,
        requires_phone_verification=True,
        estimated_monthly_capacity="~30 horas/semana (flotante, puede ser más)",
        cost="$0 (gratis)",
        blockers=[
            "Requiere verificación telefónica para Internet/GPU (paso manual del usuario)",
            "Requiere clic manual 'Run All' tras push del notebook (sin CLI para ejecutar celdas)",
            "Solo swangle funciona en T4 (WebGL2 no disponible), render ~6.7h por película",
            "Internet en sesión requiere toggle manual en Session options",
        ],
        next_steps=[
            "Usuario verifica teléfono en Kaggle (paso manual, fuera de alcance del agente)",
            "Usuario activa Internet en Session options del kernel (paso manual)",
            "Usuario hace clic 'Run All' tras push (paso manual)",
            "Integrar con verify_receipt.py para verificar salidas",
        ],
        artifacts_producible=[
            "film.mp4 (ya verificado: h264 1920x1080@30fps, audio AAC, 45.013s, 2.47MB)",
            "logs del kernel como evidencia",
        ],
        status="blocked_manual_steps",
    ),
    Opportunity(
        id="OPP-003",
        name="verify_receipt.py como verificación independiente de artefactos",
        category="verification",
        priority=1,
        evidence_available=True,
        requires_credentials=False,
        requires_phone_verification=False,
        estimated_monthly_capacity="Ilimitado (ejecución local, determinista)",
        cost="$0 (gratis, solo stdlib Python)",
        blockers=[
            "Ninguno - ya integrado en checkout (commit 4cae5f6)",
        ],
        next_steps=[
            "Usar como paso de verificación en cualquier pipeline de worker",
            "Integrar con Worker Adapter de GitHub Actions (scripts/github_actions_adapter.py)",
            "Integrar con DAG prototype (scripts/dag_prototype.py) como paso de verificación",
        ],
        artifacts_producible=[
            "receipts JSON con hallazgos y veredictos (ACCEPT/REJECT/INSUFFICIENT_EVIDENCE)",
            "SHA-256 de archivos verificados",
        ],
        status="ready",
    ),
    Opportunity(
        id="OPP-004",
        name="Registry v0.9 como motor de estado de misiones",
        category="orchestration",
        priority=2,
        evidence_available=True,
        requires_credentials=False,
        requires_phone_verification=False,
        estimated_monthly_capacity="Ilimitado (ejecución local, SQLite WAL)",
        cost="$0 (gratis, solo stdlib Python)",
        blockers=[
            "125 tests pasan, pero no conectado a worker remoto aún",
            "H2 residual: verifier usa mismo proveedor que executor (no independencia total)",
            "L3 residual: constructor de Executor crea DB inmediatamente",
        ],
        next_steps=[
            "Conectar con Worker Adapter de GitHub Actions como worker remoto",
            "Integrar con verify_receipt.py como verifier independiente",
            "Probar drill completo: enqueue → claim → execute → verify → accept",
        ],
        artifacts_producible=[
            "Matrices de estado de misiones (JSON)",
            "Eventos de auditoría append-only (JSONL)",
            "Hashes de resultados de tareas",
        ],
        status="ready_pending_worker_connection",
    ),
    Opportunity(
        id="OPP-005",
        name="Puente ChatGPT-OpenCode (extensión browse)",
        category="orchestration",
        priority=2,
        evidence_available=True,
        requires_credentials=False,
        requires_phone_verification=False,
        estimated_monthly_capacity="Ilimitado (turnos activos de OpenCode)",
        cost="$0 (gratis, extensión OpenCode Browse)",
        blockers=[
            "Solo funciona durante turnos activos del modelo (no hay temporizador nativo)",
            "Requiere pestaña de ChatGPT abierta en Chrome",
            "No puede leer contenido de ChatGPT entre turnos",
        ],
        next_steps=[
            "Usar scripts/chatgpt-directive-parser.ps1 para extraer directivas de ChatGPT",
            "Usar scripts/chatgpt-state-tracker.ps1 para evitar reprocesar",
            "Integrar con scripts/registrar.ps1 para bitácora automática",
        ],
        artifacts_producible=[
            "Planes de acción generados a partir de directivas de ChatGPT",
            "Evidencia de lectura de pestaña (prueba C-1 verificada: CHROME-BRIDGE-READ-ONLY-73164)",
        ],
        status="ready",
    ),
    Opportunity(
        id="OPP-006",
        name="Google Colab como worker de GPU (fallback)",
        category="gpu",
        priority=4,
        evidence_available=False,
        requires_credentials=True,
        requires_phone_verification=False,
        estimated_monthly_capacity="No publicado (dinámico, muy limitado)",
        cost="$0 (gratis, con límites no publicados)",
        blockers=[
            "Google no publica límites de GPU ni cuotas",
            "Puede cortar acceso a GPU sin aviso",
            "Usuarios reportan esperas de 1-5 días para recuperar acceso",
            "Requiere cuenta de Google",
        ],
        next_steps=[
            "Usar solo como último recurso si GitHub Actions y Kaggle fallan",
            "No priorizar para producción",
        ],
        artifacts_producible=[
            "Notebooks con outputs (si se logra ejecutar)",
        ],
        status="candidate_low_priority",
    ),
    Opportunity(
        id="OPP-007",
        name="Hugging Face ZeroGPU",
        category="gpu",
        priority=5,
        evidence_available=False,
        requires_credentials=True,
        requires_phone_verification=False,
        estimated_monthly_capacity="5 minutos/día (cuenta gratuita)",
        cost="$0 (gratis, dentro de cuota)",
        blockers=[
            "Solo 5 minutos/día de GPU - insuficiente para renderizado real",
            "Solo compatible con Gradio SDK",
            "Cuenta gratuita requiere email verificado y >30 días",
        ],
        next_steps=[
            "No priorizar - capacidad insuficiente para producción",
        ],
        artifacts_producible=[
            "Demostraciones muy cortas (5 min/día)",
        ],
        status="deprecated",
    ),
    Opportunity(
        id="OPP-008",
        name="Cloudflare Workers",
        category="compute",
        priority=5,
        evidence_available=False,
        requires_credentials=False,
        requires_phone_verification=False,
        estimated_monthly_capacity="100,000 requests/día, 10 ms CPU por request",
        cost="$0 (gratis, dentro de cuota)",
        blockers=[
            "10 ms de CPU por request - insuficiente para renderizado o cómputo real",
            "Sin estado persistente entre requests",
            "Sin GPU",
        ],
        next_steps=[
            "No priorizar - capacidad insuficiente para producción de renders",
        ],
        artifacts_producible=[
            "Respuestas HTTP (insuficiente para producción)",
        ],
        status="deprecated",
    ),
]


# ============================================================================
# MOTOR DE OPORTUNIDADES
# ============================================================================

class OpportunityEngine:
    """Motor para gestionar y priorizar oportunidades de ejecución real."""

    def __init__(self, opportunities: List[Opportunity]):
        self.opportunities = opportunities

    def list_by_priority(self) -> List[Opportunity]:
        return sorted(self.opportunities, key=lambda o: o.priority)

    def list_ready(self) -> List[Opportunity]:
        return [o for o in self.opportunities if o.status == "ready"]

    def list_blocked(self) -> List[Opportunity]:
        return [o for o in self.opportunities if "blocked" in o.status]

    def list_deprecated(self) -> List[Opportunity]:
        return [o for o in self.opportunities if o.status == "deprecated"]

    def get_by_id(self, opp_id: str) -> Optional[Opportunity]:
        for o in self.opportunities:
            if o.id == opp_id:
                return o
        return None

    def export_summary(self) -> Dict[str, Any]:
        return {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
            "total_opportunities": len(self.opportunities),
            "by_status": {
                "ready": len(self.list_ready()),
                "blocked": len(self.list_blocked()),
                "deprecated": len(self.list_deprecated()),
                "candidate": len([o for o in self.opportunities if o.status == "candidate"]),
            },
            "by_category": {
                cat: len([o for o in self.opportunities if o.category == cat])
                for cat in set(o.category for o in self.opportunities)
            },
            "opportunities": [o.to_dict() for o in self.list_by_priority()],
        }


# ============================================================================
# EJECUCIÓN DE DEMO
# ============================================================================

def main() -> None:
    engine = OpportunityEngine(OPPORTUNITIES)

    print("=" * 70)
    print("OPORTUNIDADES DE EJECUCIÓN REAL - Frente D")
    print("=" * 70)
    print()

    # Resumen
    summary = engine.export_summary()
    print(f"Total oportunidades: {summary['total_opportunities']}")
    print(f"  Por estado: {summary['by_status']}")
    print(f"  Por categoría: {summary['by_category']}")
    print()

    # Oportunidades listas (priority order)
    print("--- OPORTUNIDADES LISTAS (prioridad) ---")
    for o in engine.list_ready():
        print(f"  [{o.id}] {o.name} (prioridad {o.priority})")
        print(f"    Categoría: {o.category}")
        print(f"    Capacidad: {o.estimated_monthly_capacity}")
        print(f"    Costo: {o.cost}")
        print(f"    Evidencia disponible: {'SÍ' if o.evidence_available else 'NO'}")
        print(f"    Bloqueos: {', '.join(o.blockers) if o.blockers else 'Ninguno'}")
        print()
    print()

    # Oportunidades bloqueadas
    print("--- OPORTUNIDADES BLOQUEADAS ---")
    for o in engine.list_blocked():
        print(f"  [{o.id}] {o.name} (prioridad {o.priority})")
        print(f"    Categoría: {o.category}")
        print(f"    Bloqueos:")
        for b in o.blockers:
            print(f"      - {b}")
        print(f"    Próximos pasos:")
        for s in o.next_steps:
            print(f"      - {s}")
        print()
    print()

    # Oportunidades deprecadas
    print("--- OPORTUNIDADES DEPRECADAS ---")
    for o in engine.list_deprecated():
        print(f"  [{o.id}] {o.name} - {o.blockers[0] if o.blockers else 'Sin capacidad suficiente'}")
    print()

    print("=== RECOMENDACIÓN ===")
    print("1. Ejecutar OPP-001 (GitHub Actions) como worker principal - ya tiene evidencia de éxito")
    print("2. Usar OPP-002 (Kaggle) como worker secundario de GPU - requiere pasos manuales del usuario")
    print("3. Usar OPP-003 (verify_receipt.py) como verificación independiente de cualquier worker")
    print("4. No priorizar OPP-006, OPP-007, OPP-008 - capacidad insuficiente")


if __name__ == "__main__":
    main()
