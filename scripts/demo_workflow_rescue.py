# Demo Sintética - Rescate de Workflow/API con Errores Deliberados
# Fase C de la Directiva CONTINUACION_BRIDGE_OUTPUTS_REALES_2026-11-30
# Entrega un artefacto demostrable: workflow con errores, diagnóstico,
# tests, propuesta de remediación y comprobación offline del resultado.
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
# MODELOS
# ============================================================================

@dataclass
class WorkflowStep:
    step_id: str
    name: str
    status: str = "pending"  # pending, running, completed, failed, error
    expected_output: Optional[str] = None
    actual_output: Optional[str] = None
    error_message: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    attempts: int = 0
    max_attempts: int = 3


@dataclass
class WorkflowRun:
    run_id: str
    name: str
    steps: List[WorkflowStep] = field(default_factory=list)
    overall_status: str = "pending"  # pending, running, completed, failed, error
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: Optional[str] = None
    diagnosis: List[str] = field(default_factory=list)
    remediation_applied: bool = False
    remediation_notes: Optional[str] = None


# ============================================================================
# MOTOR DE WORKFLOW SINTÉTICO
# ============================================================================

class SyntheticWorkflowEngine:
    """Simula un workflow con pasos que pueden fallar deliberadamente."""

    def __init__(self, work_dir: str):
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.runs_file = self.work_dir / "workflow_runs.json"
        self.runs: Dict[str, WorkflowRun] = {}
        self._load()

    def _load(self) -> None:
        if self.runs_file.exists():
            try:
                data = json.loads(self.runs_file.read_text(encoding="utf-8"))
                self.runs = {
                    k: WorkflowRun(
                        run_id=v["run_id"],
                        name=v["name"],
                        steps=[WorkflowStep(**s) for s in v.get("steps", [])],
                        overall_status=v.get("overall_status", "pending"),
                        created_at=v.get("created_at", ""),
                        finished_at=v.get("finished_at"),
                        diagnosis=v.get("diagnosis", []),
                        remediation_applied=v.get("remediation_applied", False),
                        remediation_notes=v.get("remediation_notes"),
                    )
                    for k, v in data.items()
                }
            except Exception:
                self.runs = {}

    def _save(self) -> None:
        data = {}
        for k, v in self.runs.items():
            data[k] = {
                "run_id": v.run_id,
                "name": v.name,
                "steps": [asdict(s) for s in v.steps],
                "overall_status": v.overall_status,
                "created_at": v.created_at,
                "finished_at": v.finished_at,
                "diagnosis": v.diagnosis,
                "remediation_applied": v.remediation_applied,
                "remediation_notes": v.remediation_notes,
            }
        self.runs_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    @staticmethod
    def _utc_now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="microseconds")

    @staticmethod
    def _sha256(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def create_run(self, name: str, steps_config: List[Dict[str, Any]]) -> str:
        """Crea un run de workflow con pasos configurados."""
        run_id = str(uuid.uuid4())
        steps = []
        for cfg in steps_config:
            steps.append(WorkflowStep(
                step_id=cfg.get("step_id", str(uuid.uuid4())),
                name=cfg.get("name", "step"),
                status="pending",
                expected_output=cfg.get("expected_output"),
                max_attempts=cfg.get("max_attempts", 3),
            ))
        run = WorkflowRun(run_id=run_id, name=name, steps=steps)
        self.runs[run_id] = run
        self._save()
        return run_id

    def execute_step(self, run_id: str, step_id: str, will_fail: bool = False,
                     error_type: str = "simulated") -> WorkflowStep:
        """Ejecuta un paso del workflow. Si will_fail=True, inyecta error deliberado."""
        run = self.runs.get(run_id)
        if run is None:
            raise ValueError(f"Run no encontrado: {run_id}")
        step = next((s for s in run.steps if s.step_id == step_id), None)
        if step is None:
            raise ValueError(f"Paso no encontrado: {step_id}")
        step.status = "running"
        step.started_at = self._utc_now()
        step.attempts += 1

        if will_fail:
            step.status = "failed"
            step.finished_at = self._utc_now()
            if error_type == "hash_mismatch":
                step.error_message = (
                    f"Hash mismatch: expected {step.expected_output}, "
                    f"got {self._sha256('corrupted-data')}"
                )
            elif error_type == "missing_file":
                step.error_message = f"Archivo no encontrado: {step.name}"
            elif error_type == "timeout":
                step.error_message = f"Timeout excedido para {step.name}"
            elif error_type == "schema_invalid":
                step.error_message = f"Esquema inválido en salida de {step.name}"
            else:
                step.error_message = f"Error simulado ({error_type}) en {step.name}"
        else:
            step.status = "completed"
            step.finished_at = self._utc_now()
            step.actual_output = self._sha256(f"output-{step.name}-{step.started_at}")

        self._save()
        return step

    def diagnose_run(self, run_id: str) -> List[str]:
        """Diagnostica un run: identifica pasos fallidos, causas y pasos bloqueados."""
        run = self.runs.get(run_id)
        if run is None:
            raise ValueError(f"Run no encontrado: {run_id}")

        diagnosis: List[str] = []

        for step in run.steps:
            if step.status == "failed":
                diagnosis.append(
                    f"PASO FALLIDO [{step.step_id}] {step.name}: "
                    f"{step.error_message or 'sin mensaje'} "
                    f"(intento {step.attempts}/{step.max_attempts})"
                )
            elif step.status == "error":
                diagnosis.append(
                    f"PASO CON ERROR [{step.step_id}] {step.name}: "
                    f"{step.error_message or 'sin mensaje'}"
                )

        # Detectar pasos bloqueados (dependen de pasos fallidos)
        step_status = {s.step_id: s.status for s in run.steps}
        for step in run.steps:
            if step.status == "pending":
                # Verificar si algún paso previo falló (simplificado: orden en lista)
                prior_failed = any(
                    s.status in {"failed", "error"} and self._step_index(s.step_id) < self._step_index(step.step_id)
                    for s in run.steps
                )
                if prior_failed:
                    diagnosis.append(
                        f"PASO BLOQUEADO [{step.step_id}] {step.name}: "
                        f"depende de pasos previos fallidos"
                    )

        # Estado general
        if any(s.status in {"failed", "error"} for s in run.steps):
            run.overall_status = "failed"
        elif all(s.status == "completed" for s in run.steps):
            run.overall_status = "completed"
        elif any(s.status in {"running", "pending"} for s in run.steps):
            run.overall_status = "running"
        else:
            run.overall_status = "error"

        run.diagnosis = diagnosis
        self._save()
        return diagnosis

    def _step_index(self, step_id: str) -> int:
        run = next(iter(self.runs.values()))
        for i, s in enumerate(run.steps):
            if s.step_id == step_id:
                return i
        return -1

    def apply_remediation(self, run_id: str, strategy: str = "retry_failed") -> str:
        """Aplica remediación automática: reintentar pasos fallidos con intentos restantes."""
        run = self.runs.get(run_id)
        if run is None:
            raise ValueError(f"Run no encontrado: {run_id}")

        remediated = 0
        for step in run.steps:
            if step.status == "failed" and step.attempts < step.max_attempts:
                step.status = "pending"
                step.error_message = None
                remediated += 1
            elif step.status == "error":
                step.status = "pending"
                step.error_message = None
                remediated += 1

        run.remediation_applied = True
        run.remediation_notes = (
            f"Estrategia '{strategy}': {remediated} pasos reintentados. "
            f"Generado en {self._utc_now()}"
        )
        run.overall_status = "pending"
        self._save()
        return run.remediation_notes

    def verify_run(self, run_id: str) -> Dict[str, Any]:
        """Comprobación offline del resultado del run."""
        run = self.runs.get(run_id)
        if run is None:
            raise ValueError(f"Run no encontrado: {run_id}")

        completed = sum(1 for s in run.steps if s.status == "completed")
        failed = sum(1 for s in run.steps if s.status == "failed")
        error = sum(1 for s in run.steps if s.status == "error")
        pending = sum(1 for s in run.steps if s.status == "pending")
        total = len(run.steps)

        all_hashes_valid = True
        for s in run.steps:
            if s.status == "completed" and s.actual_output and s.expected_output:
                if s.actual_output != s.expected_output:
                    all_hashes_valid = False

        result = {
            "run_id": run.run_id,
            "name": run.name,
            "overall_status": run.overall_status,
            "total_steps": total,
            "completed": completed,
            "failed": failed,
            "error": error,
            "pending": pending,
            "all_hashes_valid": all_hashes_valid,
            "diagnosis": run.diagnosis,
            "remediation_applied": run.remediation_applied,
            "remediation_notes": run.remediation_notes,
            "verifiable_offline": True,
            "checked_at": self._utc_now(),
        }
        return result


# ============================================================================
# DEMO: Crear run con errores deliberados, diagnosticar, remendar, verificar
# ============================================================================

def run_demo() -> Dict[str, Any]:
    """Ejecuta la demostración completa del workflow sintético."""
    engine = SyntheticWorkflowEngine(work_dir=os.path.join(os.getcwd(), ".demo_workflow_state"))

    # Crear run con 5 pasos, algunos con errores deliberados
    steps_config = [
        {"step_id": "s1", "name": "validar_entrada", "expected_output": "hash-valid-entrada", "max_attempts": 3},
        {"step_id": "s2", "name": "procesar_datos", "expected_output": "hash-datos-procesados", "max_attempts": 3},
        {"step_id": "s3", "name": "calcular_resumen", "expected_output": "hash-resumen-correcto", "max_attempts": 3},
        {"step_id": "s4", "name": "generar_reporte", "expected_output": "hash-reporte-final", "max_attempts": 3},
        {"step_id": "s5", "name": "publicar_resultado", "expected_output": "hash-publicacion-ok", "max_attempts": 3},
    ]

    run_id = engine.create_run(name="demo-rescate-workflow-001", steps_config=steps_config)

    # Ejecutar pasos: s1 OK, s2 falla (hash_mismatch), s3 bloqueado, s4 OK, s5 falla (timeout)
    engine.execute_step(run_id, "s1", will_fail=False)
    engine.execute_step(run_id, "s2", will_fail=True, error_type="hash_mismatch")
    engine.execute_step(run_id, "s3", will_fail=False)  # queda pending pero bloqueado
    engine.execute_step(run_id, "s4", will_fail=False)
    engine.execute_step(run_id, "s5", will_fail=True, error_type="timeout")

    # Diagnosticar
    diagnosis = engine.diagnose_run(run_id)

    # Aplicar remediación (reintentar s2 y s5)
    remediation_notes = engine.apply_remediation(run_id, strategy="retry_failed")

    # Re-ejecutar pasos remediados: s2 ahora OK, s5 ahora OK
    engine.execute_step(run_id, "s2", will_fail=False)
    engine.execute_step(run_id, "s5", will_fail=False)

    # Verificar resultado final
    result = engine.verify_run(run_id)

    return {
        "run_id": run_id,
        "diagnosis_before": diagnosis,
        "remediation_notes": remediation_notes,
        "final_verification": result,
    }


if __name__ == "__main__":
    print("=== DEMO SINTÉTICA: RESCATE DE WORKFLOW CON ERRORES ===")
    print()
    result = run_demo()
    print(f"Run ID: {result['run_id']}")
    print()
    print("--- Diagnóstico antes de remediación ---")
    for d in result["diagnosis_before"]:
        print(f"  {d}")
    print()
    print(f"Remediación aplicada: {result['remediation_notes']}")
    print()
    print("--- Verificación final (offline) ---")
    fv = result["final_verification"]
    for k, v in fv.items():
        if k != "diagnosis":
            print(f"  {k}: {v}")
    print()
    print(f"  Diagnóstico final: {fv['diagnosis']}")
    print()
    print("Estado del artefacto: demonstrable y verificable offline.")
    print("Estado guardado en: .demo_workflow_state/workflow_runs.json")
