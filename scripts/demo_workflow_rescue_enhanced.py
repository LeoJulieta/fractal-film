# DEMO SINTÉTICA MEJORADA - Rescate de Workflow con Errores Deliberados
# Fase E3 de la Directiva CONTINUACION_BRIDGE_OUTPUTS_REALES_2026-11-30
# Artefacto demostrable y reproducible para diagnóstico y rescate de workflows.
# 100% local, offline, sin red, sin credenciales.
# NO es una solución probada en producción.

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
# MODELOS DE DATOS
# ============================================================================

@dataclass
class WorkflowStep:
    step_id: str
    name: str
    status: str = "pending"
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
    overall_status: str = "pending"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: Optional[str] = None
    diagnosis: List[str] = field(default_factory=list)
    hypothesis: List[str] = field(default_factory=list)
    remediation_applied: bool = False
    remediation_notes: Optional[str] = None
    verification: Optional[Dict[str, Any]] = None


# ============================================================================
# MOTOR DE DEMO
# ============================================================================

class RescueDemoEngine:
    """Motor de demo sintética para rescate de workflows con errores deliberados."""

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
                        hypothesis=v.get("hypothesis", []),
                        remediation_applied=v.get("remediation_applied", False),
                        remediation_notes=v.get("remediation_notes"),
                        verification=v.get("verification"),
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
                "hypothesis": v.hypothesis,
                "remediation_applied": v.remediation_applied,
                "remediation_notes": v.remediation_notes,
                "verification": v.verification,
            }
        self.runs_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    @staticmethod
    def _utc_now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="microseconds")

    @staticmethod
    def _sha256(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def create_demo_run(self, name: str = "demo-rescue-workflow-001") -> str:
        """Crea un run de demo con errores deliberados preconfigurados."""
        run_id = str(uuid.uuid4())
        steps = [
            WorkflowStep(
                step_id="s1",
                name="validar_entrada",
                expected_output=hashlib.sha256(b"entrada_valida").hexdigest(),
                max_attempts=3,
            ),
            WorkflowStep(
                step_id="s2",
                name="procesar_datos",
                expected_output="hash-declarado-pero-incorrecto",
                max_attempts=3,
            ),
            WorkflowStep(
                step_id="s3",
                name="calcular_resumen",
                expected_output="hash-resumen-esperado",
                max_attempts=3,
            ),
            WorkflowStep(
                step_id="s4",
                name="generar_reporte",
                expected_output="hash-reporte-esperado",
                max_attempts=3,
            ),
            WorkflowStep(
                step_id="s5",
                name="publicar_resultado",
                expected_output="hash-publicacion-esperada",
                max_attempts=3,
            ),
        ]
        run = WorkflowRun(run_id=run_id, name=name, steps=steps)
        self.runs[run_id] = run
        self._save()
        return run_id

    def execute_step(self, run_id: str, step_id: str, will_fail: bool = False,
                     error_type: str = "simulated") -> WorkflowStep:
        """Ejecuta un paso del workflow demo."""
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
                    f"got {self._sha256('datos-corrompidos')}"
                )
            elif error_type == "timeout":
                step.error_message = f"Timeout excedido para {step.name}"
            elif error_type == "schema_invalid":
                step.error_message = f"Esquema inválido en salida de {step.name}"
            else:
                step.error_message = f"Error simulado ({error_type}) en {step.name}"
        else:
            step.status = "completed"
            step.finished_at = self._utc_now()
            step.actual_output = self._sha256(f"salida-ok-{step.name}-{step.started_at}")

        self._save()
        return step

    def diagnose(self, run_id: str) -> List[str]:
        """Diagnostica el run: identifica fallos, pasos bloqueados y genera hipótesis."""
        run = self.runs.get(run_id)
        if run is None:
            raise ValueError(f"Run no encontrado: {run_id}")

        diagnosis: List[str] = []
        hypothesis: List[str] = []

        for step in run.steps:
            if step.status == "failed":
                diagnosis.append(
                    f"PASO FALLIDO [{step.step_id}] {step.name}: "
                    f"{step.error_message or 'sin mensaje'} "
                    f"(intento {step.attempts}/{step.max_attempts})"
                )
                if "hash" in (step.error_message or "").lower():
                    hypothesis.append(
                        f"Hipótesis [{step.step_id}]: El hash declarado no coincide con el hash real del archivo. "
                        f"Posible causa: archivo modificado tras cálculo del hash esperado, o error en cálculo del hash."
                    )
                elif "timeout" in (step.error_message or "").lower():
                    hypothesis.append(
                        f"Hipótesis [{step.step_id}]: El paso excedió el tiempo límite permitido. "
                        f"Posible causa: procesamiento pesado o recurso insuficiente."
                    )

        # Detectar pasos bloqueados por dependencia de pasos fallidos
        step_index = {s.step_id: i for i, s in enumerate(run.steps)}
        for step in run.steps:
            if step.status == "pending":
                prior_failed = any(
                    s.status in {"failed", "error"} and step_index[s.step_id] < step_index[step.step_id]
                    for s in run.steps
                )
                if prior_failed:
                    diagnosis.append(
                        f"PASO BLOQUEADO [{step.step_id}] {step.name}: "
                        f"depende de pasos previos fallidos"
                    )
                    hypothesis.append(
                        f"Hipótesis [{step.step_id}]: El paso no puede ejecutarse porque un paso previo falló. "
                        f"Es necesario resolver el fallo previo antes de reintentar este paso."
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
        run.hypothesis = hypothesis
        self._save()
        return diagnosis, hypothesis

    def remediate(self, run_id: str, strategy: str = "retry_failed") -> str:
        """Aplica remediación: reintenta pasos fallidos con intentos restantes."""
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

    def verify(self, run_id: str) -> Dict[str, Any]:
        """Verificación offline del resultado del run."""
        run = self.runs.get(run_id)
        if run is None:
            raise ValueError(f"Run no encontrado: {run_id}")

        completed = sum(1 for s in run.steps if s.status == "completed")
        failed = sum(1 for s in run.steps if s.status == "failed")
        error = sum(1 for s in run.steps if s.status == "error")
        pending = sum(1 for s in run.steps if s.status == "pending")
        total = len(run.steps)

        all_hashes_valid = True
        hash_details = []
        for s in run.steps:
            if s.status == "completed" and s.actual_output and s.expected_output:
                match = s.actual_output == s.expected_output
                hash_details.append({
                    "step": s.step_id,
                    "name": s.name,
                    "expected": s.expected_output,
                    "actual": s.actual_output,
                    "match": match,
                })
                if not match:
                    all_hashes_valid = False

        verification = {
            "run_id": run.run_id,
            "name": run.name,
            "overall_status": run.overall_status,
            "total_steps": total,
            "completed": completed,
            "failed": failed,
            "error": error,
            "pending": pending,
            "all_hashes_valid": all_hashes_valid,
            "hash_details": hash_details,
            "diagnosis": run.diagnosis,
            "hypothesis": run.hypothesis,
            "remediation_applied": run.remediation_applied,
            "remediation_notes": run.remediation_notes,
            "verifiable_offline": True,
            "checked_at": self._utc_now(),
        }
        run.verification = verification
        self._save()
        return verification

    def generate_report(self, run_id: str) -> str:
        """Genera informe legible del demo."""
        run = self.runs.get(run_id)
        if run is None:
            raise ValueError(f"Run no encontrado: {run_id}")

        lines = []
        lines.append("=" * 70)
        lines.append("DEMO SINTÉTICA - RESCATE DE WORKFLOW CON ERRORES")
        lines.append("=" * 70)
        lines.append(f"Run ID: {run.run_id}")
        lines.append(f"Nombre: {run.name}")
        lines.append(f"Estado general: {run.overall_status}")
        lines.append(f"Creado: {run.created_at}")
        if run.finished_at:
            lines.append(f"Finalizado: {run.finished_at}")
        lines.append("")

        lines.append("--- PASOS ---")
        for s in run.steps:
            status_icon = "[OK]" if s.status == "completed" else ("[XX]" if s.status == "failed" else ("!!" if s.status == "error" else "[..]"))
            lines.append(f"  [{status_icon}] {s.step_id} - {s.name}: {s.status}")
            if s.error_message:
                lines.append(f"      Error: {s.error_message}")
            if s.actual_output:
                lines.append(f"      Hash real: {s.actual_output[:16]}...")
            if s.expected_output:
                lines.append(f"      Hash esperado: {s.expected_output[:16]}...")
        lines.append("")

        lines.append("--- DIAGNÓSTICO ---")
        for d in run.diagnosis:
            lines.append(f"  {d}")
        lines.append("")

        lines.append("--- HIPÓTESIS ---")
        for h in run.hypothesis:
            lines.append(f"  {h}")
        lines.append("")

        lines.append("--- REMEDIACIÓN ---")
        if run.remediation_applied:
            lines.append(f"  Aplicada: {run.remediation_notes}")
        else:
            lines.append("  No aplicada")
        lines.append("")

        lines.append("--- VERIFICACIÓN ---")
        if run.verification:
            v = run.verification
            lines.append(f"  Estado: {v['overall_status']}")
            lines.append(f"  Pasados: {v['completed']}/{v['total_steps']}")
            lines.append(f"  Fallidos: {v['failed']}")
            lines.append(f"  Errores: {v['error']}")
            lines.append(f"  Pendientes: {v['pending']}")
            lines.append(f"  Todos los hashes válidos: {v['all_hashes_valid']}")
            lines.append(f"  Verificable offline: {v['verifiable_offline']}")
        lines.append("")

        lines.append("--- LIMITACIONES Y RIESGOS ---")
        lines.append("  - Demo sintética, no representa carga de trabajo real")
        lines.append("  - No hay operaciones de red ni credenciales involucradas")
        lines.append("  - La remediación es simulada dentro del fixture")
        lines.append("  - No afirma ser solución probada en producción")
        lines.append("=" * 70)

        return "\n".join(lines)


def run_demo() -> Dict[str, Any]:
    """Ejecuta la demostración completa del workflow sintético."""
    engine = RescueDemoEngine(work_dir=os.path.join(os.getcwd(), ".demo_workflow_state_e3"))

    # Crear run con errores deliberados
    run_id = engine.create_demo_run(name="demo-rescate-workflow-001")

    # Ejecutar pasos: s1 OK, s2 falla (hash_mismatch), s3 bloqueado, s4 OK, s5 falla (timeout)
    engine.execute_step(run_id, "s1", will_fail=False)
    engine.execute_step(run_id, "s2", will_fail=True, error_type="hash_mismatch")
    engine.execute_step(run_id, "s3", will_fail=False)  # queda pendiente, bloqueado
    engine.execute_step(run_id, "s4", will_fail=False)
    engine.execute_step(run_id, "s5", will_fail=True, error_type="timeout")

    # Diagnosticar
    diagnosis, hypothesis = engine.diagnose(run_id)

    # Aplicar remediación
    remediation_notes = engine.remediate(run_id, strategy="retry_failed")

    # Re-ejecutar pasos remediados: s2 ahora OK, s5 ahora OK
    engine.execute_step(run_id, "s2", will_fail=False)
    engine.execute_step(run_id, "s5", will_fail=False)

    # Verificar resultado final
    verification = engine.verify(run_id)

    # Generar informe legible
    report_text = engine.generate_report(run_id)

    return {
        "run_id": run_id,
        "run": engine.runs[run_id],
        "diagnosis_before": diagnosis,
        "hypothesis_before": hypothesis,
        "remediation_notes": remediation_notes,
        "verification": verification,
        "report_text": report_text,
    }


if __name__ == "__main__":
    print("=" * 70)
    print("DEMO SINTÉTICA MEJORADA - RESCATE DE WORKFLOW CON ERRORES")
    print("=" * 70)
    print()

    result = run_demo()

    print(result["report_text"])

    # Guardar informe
    report_path = Path(".demo_workflow_state_e3") / "demo_report.txt"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(result["report_text"], encoding="utf-8")
    print(f"\nInforme guardado en: {report_path}")

    # Guardar datos estructurados
    data_path = Path(".demo_workflow_state_e3") / "demo_data.json"
    run = result["run"]
    data = {
        "run_id": run.run_id,
        "name": run.name,
        "overall_status": run.overall_status,
        "steps": [asdict(s) for s in run.steps],
        "diagnosis": run.diagnosis,
        "hypothesis": run.hypothesis,
        "remediation_applied": run.remediation_applied,
        "remediation_notes": run.remediation_notes,
        "verification": run.verification,
    }
    data_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Datos estructurados guardados en: {data_path}")
