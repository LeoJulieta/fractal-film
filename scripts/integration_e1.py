# Prototipo de Integración E1 - Puente ChatGPT-OpenCode con DAG y Oportunidades
# Directiva Acumulativa E - Frente E1
# Integra: monitor-chatgpt.ps1, chatgpt-directive-parser.ps1, chatgpt-state-tracker.ps1,
# dag_prototype.py, opportunities_engine.py, demo_workflow_rescue.py, verify_receipt.py
# 100% local, offline, sin red, sin credenciales, sin modificaciones a archivos existentes.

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
# RUTAS Y CONFIGURACIÓN
# ============================================================================

CHECKOUT_ROOT = Path("C:/Users/Usuario/Documents/Proyecto predeterminado/fractal-film")
STATE_DIR = CHECKOUT_ROOT / ".integration_e_state"
STATE_DIR.mkdir(parents=True, exist_ok=True)

DIRECTIVES_LOG = STATE_DIR / "directives_received.jsonl"
PLANS_LOG = STATE_DIR / "plans_generated.jsonl"
RESULTS_LOG = STATE_DIR / "results_produced.jsonl"


# ============================================================================
# MODELOS DE DATOS DE INTEGRACIÓN
# ============================================================================

@dataclass
class DirectiveInput:
    raw_text: str
    source: str  # "synthetic", "chatgpt_paste", etc.
    received_at: str
    directive_id: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ValidationResult:
    directive_id: str
    valid: bool
    errors: List[str]
    scope_ok: bool
    restrictions_ok: bool
    budget_ok: bool

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TaskProposal:
    task_id: str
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
    status: str  # "proposed", "accepted", "rejected", "executed"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ExecutionResult:
    task_id: str
    status: str  # "ok", "failed", "rejected", "skipped"
    evidence: Dict[str, Any]
    findings: List[str]
    verdict: str  # "accept", "reject", "insufficient"
    artifacts: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ============================================================================
# MOTOR DE INTEGRACIÓN E1
# ============================================================================

class IntegrationEngine:
    """Orquesta la integración entre componentes existentes del puente."""

    def __init__(self, state_dir: Path = STATE_DIR):
        self.state_dir = state_dir
        self.state_dir.mkdir(parents=True, exist_ok=True)

        # Importar componentes existentes sin modificarlos
        sys.path.insert(0, str(CHECKOUT_ROOT / "scripts"))
        try:
            from dag_prototype import DagEngine, ENQUEUED, CLAIMED, STARTED, ATTEMPTED, COMPLETED, VERIFIED, ACCEPTED, FAILED, INTERRUPTED, RECOVERED
            self.dag_engine = DagEngine(state_dir=str(state_dir / "dag_subdir"))
            self.dag_available = True
        except Exception as e:
            self.dag_engine = None
            self.dag_available = False
            self._integration_error = f"DAG no disponible: {e}"

        try:
            from opportunities_engine import OpportunityEngine, OPPORTUNITIES
            self.opp_engine = OpportunityEngine(OPPORTUNITIES)
            self.opp_available = True
        except Exception as e:
            self.opp_engine = None
            self.opp_available = False
            self._opp_error = f"Oportunidades no disponible: {e}"

        self.directives_processed: List[DirectiveInput] = []
        self.plans_generated: List[Dict[str, Any]] = []
        self.results_produced: List[ExecutionResult] = []

    # ----- E1.1: Recibir directiva sintética -----
    def receive_directive(self, raw_text: str, source: str = "synthetic") -> DirectiveInput:
        directive_id = str(uuid.uuid4())
        directive = DirectiveInput(
            raw_text=raw_text,
            source=source,
            received_at=datetime.now(timezone.utc).isoformat(timespec="microseconds"),
            directive_id=directive_id,
        )
        self.directives_processed.append(directive)
        self._append_log(DIRECTIVES_LOG, directive.to_dict())
        return directive

    # ----- E1.2: Validar formato, scope, restricciones y presupuesto -----
    def validate_directive(self, directive: DirectiveInput) -> ValidationResult:
        errors: List[str] = []
        scope_ok = True
        restrictions_ok = True
        budget_ok = True

        text = directive.raw_text

        # Validar formato mínimo
        if not text or not text.strip():
            errors.append("Directiva vacía")
            valid = False
            return ValidationResult(directive.directive_id, False, errors, False, False, False)

        # Detectar operaciones prohibidas (según REGLAS.md)
        prohibited_patterns = [
            r"git\s+push", r"git\s+commit", r"git\s+merge",
            r"despliegue|deploy", r"curl\b", r"wget\b",
            r"invoke-webrequest", r"http[s]?://",
            r"credencial|api.key|api_key|password|token",
            r"red\s*\(|red\s*=|network\s*=",
        ]
        import re
        for pattern in prohibited_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                restrictions_ok = False
                errors.append(f"Operación prohibida detectada: {pattern}")

        # Validar scope: debe mencionar al menos un dominio conocido
        scope_keywords = ["verify_receipt", "dag", "workflow", "receipt", "mission", "task", "opportunity", "kaggle", "github actions"]
        if not any(kw.lower() in text.lower() for kw in scope_keywords):
            scope_ok = False
            errors.append("Scope no reconocido: no se menciona dominio conocido (verify_receipt, dag, workflow, etc.)")

        # Validar presupuesto: no exceder límites del DAG
        if len(text) > 48000:
            budget_ok = False
            errors.append("Texto excede límite de 48,000 caracteres")

        valid = len(errors) == 0

        result = ValidationResult(
            directive_id=directive.directive_id,
            valid=valid,
            errors=errors,
            scope_ok=scope_ok,
            restrictions_ok=restrictions_ok,
            budget_ok=budget_ok,
        )
        return result

    # ----- E1.3: Generar plan DAG -----
    def generate_plan(self, directive: DirectiveInput, validation: ValidationResult) -> List[TaskProposal]:
        proposals: List[TaskProposal] = []

        if not validation.valid:
            return proposals

        text_lower = directive.raw_text.lower()

        # Propuesta basada en palabras clave detectadas
        if "verify_receipt" in text_lower or "receipt" in text_lower:
            proposals.append(TaskProposal(
                task_id=str(uuid.uuid4()),
                objective="Verificar integridad de archivos mediante verify_receipt.py",
                scope="Validar SHA-256 de archivos listados en mission_pack.json contra receipt",
                dependencies=[],
                resource_budget={"max_execution_seconds": 30, "max_memory_mb": 64},
                timebox_seconds=30,
                risk="bajo",
                acceptance_criteria=["Todos los archivos tienen hash coincidente", "Receipt generado con solo hashes"],
                expected_evidence=["receipt JSON con hallazgos y veredicto"],
                stop_conditions=["Hash mismatch detectado", "Archivo faltante"],
                delegation_depth=1,
                status="proposed",
            ))

        if "dag" in text_lower or "mission" in text_lower:
            proposals.append(TaskProposal(
                task_id=str(uuid.uuid4()),
                objective="Ejecutar misión a través del DAG de tareas",
                scope="Registrar misión en DAG, ejecutar ciclo de vida, verificar resultado",
                dependencies=[],
                resource_budget={"max_execution_seconds": 60, "max_memory_mb": 128},
                timebox_seconds=60,
                risk="medio",
                acceptance_criteria=["Misión llega a estado ACCEPTED o FAILED", "Eventos de auditoría registrados"],
                expected_evidence=["Matriz de estados del DAG", "Receipt de verificación"],
                stop_conditions=["Misión rechazada por verifier", "Superado número de intentos"],
                delegation_depth=2,
                status="proposed",
            ))

        if "opportunity" in text_lower or "oportunidad" in text_lower:
            proposals.append(TaskProposal(
                task_id=str(uuid.uuid4()),
                objective="Evaluar oportunidades de ejecución real",
                scope="Listar oportunidades disponibles, filtrar por prioridad y estado",
                dependencies=[],
                resource_budget={"max_execution_seconds": 10, "max_memory_mb": 32},
                timebox_seconds=10,
                risk="bajo",
                acceptance_criteria=["Lista de oportunidades generada", "Prioridades asignadas"],
                expected_evidence=["Informe de oportunidades exportado"],
                stop_conditions=["No hay oportunidades disponibles"],
                delegation_depth=1,
                status="proposed",
            ))

        # Guardar planes generados
        for p in proposals:
            self.plans_generated.append({
                "directive_id": directive.directive_id,
                "proposal": p.to_dict(),
                "generated_at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
            })
        self._append_log(PLANS_LOG, {"directive_id": directive.directive_id, "proposals_count": len(proposals)})

        return proposals

    # ----- E1.4: Registrar estado e idempotencia -----
    def register_task_in_dag(self, proposal: TaskProposal) -> Optional[str]:
        if not self.dag_available:
            return None
        task_id = self.dag_engine.enqueue(
            task_text=proposal.objective,
            idempotency_key=proposal.task_id,
            max_attempts=3,
            context_files=[],
            acceptance_criteria=proposal.acceptance_criteria,
            metadata={"source": "integration_e1", "proposal_id": proposal.task_id},
        )
        return task_id

    # ----- E1.5: Ejecutar tareas de prueba sobre fixtures -----
    def execute_test_task(self, task_id: str, fixture_type: str = "verify_receipt") -> ExecutionResult:
        """Ejecuta una tarea de prueba sobre un fixture sintético (sin red, sin credenciales)."""
        evidence: Dict[str, Any] = {}
        findings: List[str] = []
        verdict: str = "reject"
        artifacts: List[str] = []

        if fixture_type == "verify_receipt":
            # Usar verify_receipt.py existente como verificador independiente
            import subprocess
            mission_pack = CHECKOUT_ROOT / "mission_pack.json"
            receipt = CHECKOUT_ROOT / "mission_pack.receipt.json"
            if mission_pack.exists() and receipt.exists():
                try:
                    proc = __import__("subprocess").run(
                        ["python", str(mission_pack.parent / "verify_receipt.py"), str(mission_pack), str(receipt)],
                        capture_output=True, text=True, timeout=30,
                    )
                    evidence["stdout"] = proc.stdout
                    evidence["stderr"] = proc.stderr
                    evidence["returncode"] = proc.returncode
                    if proc.returncode == 0:
                        verdict = "accept"
                        findings = ["Verificación exitosa: todos los hashes coinciden"]
                        artifacts.append("mission_pack.receipt.json")
                    else:
                        verdict = "reject"
                        findings = [f"Verificación falló con código {proc.returncode}: {proc.stderr[:200]}"]
                except Exception as e:
                    verdict = "reject"
                    findings = [f"Error ejecutando verificación: {str(e)}"]
            else:
                verdict = "reject"
                findings = ["mission_pack.json o mission_pack.receipt.json no encontrados"]

        result = ExecutionResult(
            task_id=task_id,
            status="ok" if verdict == "accept" else "failed",
            evidence=evidence,
            findings=findings,
            verdict=verdict,
            artifacts=artifacts,
        )
        self.results_produced.append(result)
        self._append_log(RESULTS_LOG, result.to_dict())
        return result

    # ----- E1.6: Producir reporte consolidado -----
    def generate_consolidated_report(self) -> Dict[str, Any]:
        return {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
            "directives_processed": len(self.directives_processed),
            "plans_generated": len(self.plans_generated),
            "results_produced": len(self.results_produced),
            "dag_available": self.dag_available,
            "opportunities_available": self.opp_available,
            "directives": [d.to_dict() for d in self.directives_processed],
            "plans": self.plans_generated,
            "results": [r.to_dict() for r in self.results_produced],
            "dag_health": self.dag_engine.health() if self.dag_available else None,
            "opportunity_summary": self.opp_engine.export_summary() if self.opp_available else None,
        }

    # ----- Utilidades -----
    def _append_log(self, path: Path, data: Dict[str, Any]) -> None:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(data, ensure_ascii=False) + "\n")

    def run_full_cycle(self, raw_text: str, source: str = "synthetic") -> Dict[str, Any]:
        """Ejecuta el ciclo completo: recibir → validar → planificar → ejecutificar → reportar."""
        directive = self.receive_directive(raw_text, source)
        validation = self.validate_directive(directive)

        report: Dict[str, Any] = {
            "directive_id": directive.directive_id,
            "validation": validation.to_dict(),
            "plans": [],
            "results": [],
        }

        if validation.valid:
            proposals = self.generate_plan(directive, validation)
            report["plans"] = [p.to_dict() for p in proposals]

            for p in proposals:
                # Registrar en DAG si está disponible
                if self.dag_available:
                    dag_task_id = self.register_task_in_dag(p)
                    p.metadata = {"dag_task_id": dag_task_id} if dag_task_id else {}

                # Ejecutar tarea de prueba si es de tipo verify_receipt
                if "verify_receipt" in p.objective.lower() or "receipt" in p.objective.lower():
                    result = self.execute_test_task(p.task_id, fixture_type="verify_receipt")
                    report["results"].append(result.to_dict())

        report["consolidated"] = self.generate_consolidated_report()
        return report


# ============================================================================
# EJEMPLO DE USO
# ============================================================================

if __name__ == "__main__":
    engine = IntegrationEngine()

    # Directiva sintética de prueba
    directive_text = """
    DIRECTIVA DE PRUEBA E1
    Objetivo: Verificar integridad de archivos del proyecto usando verify_receipt.py y generar receipt.
    Scope: Validar mission_pack.json contra mission_pack.receipt.py usando verify_receipt.py.
    Restricciones: Sin red, sin credenciales, solo archivos locales.
    Presupuesto: max 30 segundos, 64 MB memoria.
    """

    report = engine.run_full_cycle(directive_text, source="synthetic_e1_test")

    print("=== INTEGRACIÓN E1 - REPORTE CONSOLIDADO ===")
    print(f"Directiva ID: {report['directive_id']}")
    print(f"Válida: {report['validation']['valid']}")
    validation_errors = report['validation'].get('errors', [])
    if not validation_errors:
        print("Errores: Ninguno")
    else:
        print(f"Errores: {validation_errors}")
    print(f"Planes generados: {len(report['plans'])}")
    print(f"Resultados: {len(report['results'])}")
    for r in report['results']:
        print(f"  - Tarea {r['task_id']}: veredicto={r['verdict']}, estado={r['status']}")

    # Guardar reporte
    report_path = STATE_DIR / "consolidated_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"\nReporte guardado en: {report_path}")
