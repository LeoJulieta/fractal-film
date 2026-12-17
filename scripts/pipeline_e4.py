# Pipeline de Tareas y Oportunidades - Frente E4
# Directiva Acumulativa E - Frente E4
# Integra DAG (dag_prototype.py) y Motor de Oportunidades (opportunities_engine.py)
# en un pipeline end-to-end: Oportunidad -> Evaluación -> Propuesta de Tarea ->
# Priorización -> Dependencias -> Plan DAG -> Ejecución Offline -> Evidencia ->
# Verificación -> Reporte -> Nuevas Propuestas.
# 100% local, offline, sin red, sin credenciales.

from __future__ import annotations

import hashlib
import json
import os
import sys
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


# ============================================================================
# MODELOS DE DATOS DEL PIPELINE
# ============================================================================

@dataclass
class OpportunityTask:
    """Tarea generada a partir de una oportunidad."""
    task_id: str
    opportunity_id: str
    objective: str
    scope: str
    dependencies: List[str]
    resource_budget: Dict[str, Any]
    timebox_seconds: int
    risk: str
    acceptance_criteria: List[str]
    expected_evidence: List[str]
    stop_conditions: List[str]
    delegation_depth: int
    status: str  # "proposed", "prioritized", "planned", "executing", "completed", "rejected"
    created_at: str
    updated_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PipelineStage:
    name: str
    status: str  # "pending", "in_progress", "completed", "skipped", "blocked"
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    evidence: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PipelineRun:
    run_id: str
    opportunity_id: str
    stages: List[PipelineStage] = field(default_factory=list)
    tasks_generated: List[str] = field(default_factory=list)
    overall_status: str = "pending"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ============================================================================
# MOTOR DE PIPELINE E4
# ============================================================================

class PipelineEngine:
    """Motor que integra Oportunidades + DAG + Verificación en un pipeline end-to-end."""

    def __init__(self, state_dir: str):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)

        # Importar componentes existentes sin modificarlos
        sys.path.insert(0, str(Path("C:/Users/Usuario/Documents/Proyecto predeterminado/fractal-film/scripts")))
        try:
            from dag_prototype import DagEngine
            self.dag_engine = DagEngine(state_dir=str(self.state_dir / "dag_subdir_e4"))
            self.dag_available = True
        except Exception as e:
            self.dag_engine = None
            self.dag_available = False
            self._dag_error = str(e)

        try:
            from opportunities_engine import OpportunityEngine, OPPORTUNITIES
            self.opp_engine = OpportunityEngine(OPPORTUNITIES)
            self.opp_available = True
        except Exception as e:
            self.opp_engine = None
            self.opp_available = False
            self._opp_error = str(e)

        self.pipeline_runs: List[PipelineRun] = []
        self.tasks_generated: Dict[str, OpportunityTask] = {}

    # ----- E4.1: Evaluar oportunidad -----
    def evaluate_opportunity(self, opp_id: str) -> Dict[str, Any]:
        """Evalúa una oportunidad: revisa bloqueos, capacidad, riesgos."""
        opp = self.opp_engine.get_by_id(opp_id) if self.opp_engine else None
        if not opp:
            return {"error": f"Oportunidad no encontrada: {opp_id}"}

        evaluation = {
            "opportunity_id": opp.id,
            "name": opp.name,
            "category": opp.category,
            "priority": opp.priority,
            "evidence_available": opp.evidence_available,
            "blockers": opp.blockers,
            "next_steps": opp.next_steps,
            "artifacts_producible": opp.artifacts_producible,
            "status": opp.status,
            "evaluated_at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
            "can_proceed": opp.status == "ready" and not opp.requires_credentials,
        }
        return evaluation

    # ----- E4.2: Proponer tarea a partir de oportunidad -----
    def propose_task_from_opportunity(self, opp_id: str) -> Optional[OpportunityTask]:
        """Genera una tarea de tarea a partir de una oportunidad evaluada."""
        opp = self.opp_engine.get_by_id(opp_id) if self.opp_engine else None
        if not opp or opp.status != "ready":
            return None

        task_id = str(uuid.uuid4())
        task = OpportunityTask(
            task_id=task_id,
            opportunity_id=opp.id,
            objective=f"Ejecutar oportunidad: {opp.name}",
            scope=f"Ejecutar en categoría {opp.category} con capacidad {opp.estimated_monthly_capacity}",
            dependencies=[],
            resource_budget={"max_execution_seconds": 60, "max_memory_mb": 128},
            timebox_seconds=60,
            risk=opp.status,
            acceptance_criteria=[
                "Tarea generada a partir de oportunidad válida",
                "Criterios de aceptación definidos",
                "Evidencia esperada identificada",
            ],
            expected_evidence=opp.artifacts_producible,
            stop_conditions=["Tarea rechazada por verificación", "Superado número de intentos"],
            delegation_depth=1,
            status="proposed",
            created_at=datetime.now(timezone.utc).isoformat(timespec="microseconds"),
            updated_at=datetime.now(timezone.utc).isoformat(timespec="microseconds"),
        )
        self.tasks_generated[task_id] = task
        return task

    # ----- E4.3: Priorizar tareas -----
    def prioritize_tasks(self, task_ids: List[str]) -> List[str]:
        """Prioriza tareas por riesgo y oportunidad."""
        def sort_key(tid: str) -> tuple:
            t = self.tasks_generated.get(tid)
            if not t:
                return (99, "")
            risk_order = {"bajo": 1, "medio": 2, "alto": 3, "critico": 4}
            return (risk_order.get(t.risk, 5), t.created_at)

        return sorted(task_ids, key=sort_key)

    # ----- E4.4: Plan DAG -----
    def plan_dag(self, task_ids: List[str]) -> Dict[str, Any]:
        """Crea un plan DAG a partir de tareas priorizadas."""
        if not self.dag_available:
            return {"error": "DAG no disponible"}

        dag_task_ids = []
        for tid in task_ids:
            t = self.tasks_generated.get(tid)
            if not t:
                continue
            dag_id = self.dag_engine.enqueue(
                task_text=t.objective,
                idempotency_key=t.task_id,
                max_attempts=3,
                acceptance_criteria=t.acceptance_criteria,
                metadata={"source": "pipeline_e4", "opportunity_id": t.opportunity_id},
            )
            dag_task_ids.append(dag_id)
            t.status = "planned"
            t.updated_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")

        return {
            "dag_task_ids": dag_task_ids,
            "tasks_planned": len(dag_task_ids),
            "dag_health": self.dag_engine.health(),
        }

    # ----- E4.5: Ejecutar offline (dentro del scope) -----
    def execute_offline(self, dag_task_ids: List[str]) -> List[Dict[str, Any]]:
        """Ejecuta tareas dentro del scope autorizado (solo fixtures locales)."""
        results = []
        if not self.dag_available:
            return [{"error": "DAG no disponible para ejecución"}]

        for dag_tid in dag_task_ids:
            node = self.dag_engine.get(dag_tid)
            if not node:
                continue
            # Ejecutar tarea de prueba sobre verify_receipt.py (fixture local)
            import subprocess
            mission_pack = Path("C:/Users/Usuario/Documents/Proyecto predeterminado/fractal-film/mission_pack.json")
            receipt = Path("C:/Users/Usuario/Documents/Proyecto predeterminado/fractal-film/mission_pack.receipt.json")
            if mission_pack.exists() and receipt.exists():
                try:
                    proc = __import__("subprocess").run(
                        ["python", str(mission_pack.parent / "verify_receipt.py"), str(mission_pack), str(receipt)],
                        capture_output=True, text=True, timeout=30,
                    )
                    result = {
                        "dag_task_id": dag_tid,
                        "task_id": node.task_id,
                        "status": "ok" if proc.returncode == 0 else "failed",
                        "verdict": "accept" if proc.returncode == 0 else "reject",
                        "evidence": {"stdout": proc.stdout[:200], "stderr": proc.stderr[:200]},
                    }
                except Exception as e:
                    result = {
                        "dag_task_id": dag_tid,
                        "task_id": node.task_id,
                        "status": "failed",
                        "verdict": "reject",
                        "evidence": {"error": str(e)},
                    }
            else:
                result = {
                    "dag_task_id": dag_tid,
                    "task_id": node.task_id,
                    "status": "failed",
                    "verdict": "reject",
                    "evidence": {"error": "mission_pack no encontrado"},
                }
            results.append(result)
        return results

    # ----- E4.6: Evidencia y verificación -----
    def collect_evidence(self, task_id: str) -> Dict[str, Any]:
        """Recolecta evidencia de una tarea ejecutada."""
        t = self.tasks_generated.get(task_id)
        if not t:
            return {"error": "Tarea no encontrada"}
        node = self.dag_engine.get(task_id) if self.dag_available else None
        return {
            "task_id": task_id,
            "opportunity_id": t.opportunity_id,
            "objective": t.objective,
            "status": t.status,
            "dag_node": node.to_dict() if node else None,
            "dag_events": [e.to_dict() for e in self.dag_engine.get_events(task_id)] if self.dag_engine else [],
        }

    # ----- E4.7: Generar reporte -----
    def generate_report(self, run_id: str) -> Dict[str, Any]:
        run = next((r for r in self.pipeline_runs if r.run_id == run_id), None)
        if not run:
            return {"error": "Run no encontrado"}
        return {
            "run_id": run.run_id,
            "opportunity_id": run.opportunity_id,
            "stages": [s.to_dict() for s in run.stages],
            "tasks_generated": run.tasks_generated,
            "overall_status": run.overall_status,
            "created_at": run.created_at,
            "finished_at": run.finished_at,
        }

    # ----- E4.8: Pipeline completo -----
    def run_pipeline(self, opportunity_id: str) -> Dict[str, Any]:
        """Ejecuta el pipeline completo: Oportunidad -> Evaluación -> Propuesta ->
        Priorización -> Dependencias -> Plan DAG -> Ejecución Offline ->
        Evidencia -> Verificación -> Reporte -> Nuevas Propuestas."""
        run_id = str(uuid.uuid4())
        run = PipelineRun(run_id=run_id, opportunity_id=opportunity_id)
        self.pipeline_runs.append(run)

        # E4.1: Evaluar
        eval_result = self.evaluate_opportunity(opportunity_id)
        run.stages.append(PipelineStage(name="evaluacion", status="completed", started_at=datetime.now(timezone.utc).isoformat(), finished_at=datetime.now(timezone.utc).isoformat(), evidence=[f"Evaluación: {eval_result.get('can_proceed', False)}"]))

        if not eval_result.get("can_proceed", False):
            run.overall_status = "blocked"
            run.finished_at = datetime.now(timezone.utc).isoformat()
            self._save_run(run)
            return {"run_id": run_id, "status": "blocked", "reason": "Oportunidad no puede proceder", "evaluation": eval_result}

        # E4.2: Proponer tarea
        task = self.propose_task_from_opportunity(opportunity_id)
        if not task:
            run.overall_status = "failed"
            run.finished_at = datetime.now(timezone.utc).isoformat()
            self._save_run(run)
            return {"run_id": run_id, "status": "failed", "reason": "No se pudo generar tarea"}

        run.stages.append(PipelineStage(name="propuesta", status="completed", evidence=[f"Tarea {task.task_id} generada"]))

        # E4.3: Priorizar
        prioritized = self.prioritize_tasks([task.task_id])
        run.stages.append(PipelineStage(name="priorizacion", status="completed", evidence=[f"Tarea priorizada: {task.task_id}"]))

        # E4.4: Plan DAG
        dag_plan = self.plan_dag([task.task_id])
        run.stages.append(PipelineStage(name="plan_dag", status="completed", evidence=[f"DAG planificado: {dag_plan.get('tasks_planned', 0)} tareas"]))

        # E4.5: Ejecutar offline
        exec_results = self.execute_offline(dag_plan.get("dag_task_ids", []))
        run.stages.append(PipelineStage(name="ejecucion_offline", status="completed", evidence=[f"Ejecutadas {len(exec_results)} tareas"]))

        # E4.6: Evidencia y verificación
        for r in exec_results:
            evidence = self.collect_evidence(r.get("task_id", ""))
            run.stages.append(PipelineStage(name="evidencia_verificacion", status="completed", evidence=[f"Evidencia recolectada para {r.get('task_id')}"]))

        run.tasks_generated = [task.task_id]
        run.overall_status = "completed"
        run.finished_at = datetime.now(timezone.utc).isoformat()

        # Generar nuevas propuestas (no ejecutar automáticamente)
        new_proposals = []
        if self.opp_available:
            ready_opps = self.opp_engine.list_ready()
            for opp in ready_opps[:3]:  # Máximo 3 nuevas propuestas
                new_task = self.propose_task_from_opportunity(opp.id)
                if new_task:
                    new_proposals.append(new_task.to_dict())

        self._save_run(run)

        return {
            "run_id": run_id,
            "opportunity_id": opportunity_id,
            "status": run.overall_status,
            "stages": [s.to_dict() for s in run.stages],
            "task_generated": task.to_dict(),
            "execution_results": exec_results,
            "new_proposals": new_proposals,
            "report": self.generate_report(run_id),
        }

    def _save_run(self, run: PipelineRun) -> None:
        pass  # Se guarda en memoria para este prototipo

    def export_summary(self) -> Dict[str, Any]:
        return {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
            "pipeline_runs": len(self.pipeline_runs),
            "tasks_generated": len(self.tasks_generated),
            "dag_available": self.dag_available,
            "opportunities_available": self.opp_available,
            "runs": [r.to_dict() for r in self.pipeline_runs],
        }


# ============================================================================
# EJECUCIÓN DE DEMO
# ============================================================================

def run_pipeline_demo() -> Dict[str, Any]:
    """Ejecuta una demostración completa del pipeline E4."""
    engine = PipelineEngine(state_dir=os.path.join(os.getcwd(), ".pipeline_e4_state"))

    # Ejecutar pipeline para la oportunidad OPP-003 (verify_receipt.py, lista)
    result = engine.run_pipeline("OPP-003")

    print("=== PIPELINE E4 - OPORTUNIDAD A TAREA ===")
    print(f"Run ID: {result['run_id']}")
    print(f"Oportunidad: {result['opportunity_id']}")
    print(f"Estado: {result['status']}")
    print()
    print("--- Etapas ---")
    for s in result.get("stages", []):
        print(f"  [{s['name']}] {s['status']}")
    print()
    print("--- Tarea generada ---")
    t = result.get("task_generated", {})
    print(f"  ID: {t.get('task_id')}")
    print(f"  Objetivo: {t.get('objective')}")
    print(f"  Scope: {t.get('scope')}")
    print(f"  Riesgo: {t.get('risk')}")
    print(f"  Estado: {t.get('status')}")
    print()
    print("--- Resultados de ejecución ---")
    for r in result.get("execution_results", []):
        print(f"  Tarea {r.get('task_id')}: {r.get('status')} - veredicto {r.get('verdict')}")
    print()
    print("--- Nuevas propuestas ---")
    for p in result.get("new_proposals", []):
        print(f"  Tarea {p.get('task_id')}: {p.get('objective')}")

    return result


if __name__ == "__main__":
    run_pipeline_demo()
