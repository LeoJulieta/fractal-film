# Worker Adapter para GitHub Actions - Frente F4
# Directiva Acumulativa F - Frente F4
# Adaptador listo para conectar con GitHub Actions, Codespaces u otros workers remotos.
# 100% local, offline, sin red, sin credenciales, sin dispatch remoto.
# Solo prepara la interfaz; no activa operaciones remotas.

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable


# ============================================================================
# CONTRATO DEL WORKER ADAPTER
# ============================================================================

@dataclass
class MissionSpec:
    """Especificación de misión enviada al worker."""
    mission_id: str
    objective: str
    scope: str
    resource_budget: Dict[str, Any]
    max_attempts: int
    timeout_seconds: int
    acceptance_criteria: List[str]
    expected_evidence: List[str]
    stop_conditions: List[str]
    delegation_depth: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class WorkerResult:
    """Resultado devuelto por el worker."""
    task_id: str
    status: str  # completed, failed, rejected, skipped
    artifact_sha256: Optional[str]
    findings: List[str]
    verdict: str  # accept, reject, insufficient
    artifacts: List[str]
    execution_time_seconds: float
    worker_id: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class HealthStatus:
    """Estado de salud del adapter."""
    status: str  # ok, degraded, unavailable
    checks: Dict[str, bool]
    message: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@runtime_checkable
class WorkerAdapterProtocol(Protocol):
    """Interfaz uniforme para cualquier worker adapter."""

    def describe_capabilities(self) -> Dict[str, Any]:
        ...

    def validate_mission(self, mission: MissionSpec) -> Dict[str, Any]:
        ...

    def validate_budget(self, budget: Dict[str, Any]) -> Dict[str, Any]:
        ...

    def prepare(self, mission: MissionSpec) -> str:  # returns task_id
        ...

    def execute(self, task_id: str) -> WorkerResult:
        ...

    def cancel(self, task_id: str) -> bool:
        ...

    def collect_evidence(self, task_id: str) -> Dict[str, Any]:
        ...

    def health(self) -> HealthStatus:
        ...


# ============================================================================
# WORKER ADAPTER FIXTURE (simulado, sin conexión remota)
# ============================================================================

class WorkerAdapterFixture:
    """
    Implementación de prueba del Worker Adapter para GitHub Actions.
    
    NO realiza operaciones remotas. Simula el comportamiento de un worker
    remoto para pruebas de contrato y desarrollo local.
    """

    def __init__(self, worker_id: Optional[str] = None):
        self.worker_id = worker_id or f"worker-{uuid.uuid4().hex[:8]}"
        self.missions: Dict[str, MissionSpec] = {}
        self.results: Dict[str, WorkerResult] = {}
        self.cancelled: set[str] = set()

    # ---- Capacidades ----
    def describe_capabilities(self) -> Dict[str, Any]:
        return {
            "name": "github-actions-worker-adapter-fixture",
            "version": "0.1.0",
            "worker_id": self.worker_id,
            "worker_type": "github-actions",
            "supports_dispatch": True,
            "supports_poll": True,
            "supports_fetch_artifact": True,
            "supports_build_receipt": True,
            "supports_cancel": True,
            "supports_collect_evidence": True,
            "supports_health": True,
            "max_concurrent_tasks": 1,
            "timeout_default_seconds": 300,
            "max_retries": 3,
            "idempotent_by_mission_id": True,
            "external_side_effects": False,  # No hay efectos remotos reales
            "requires_credentials": False,
        }

    # ----- Validación de misión -----
    def validate_mission(self, mission: MissionSpec) -> Dict[str, Any]:
        errors: List[str] = []

        if not mission.mission_id or not mission.mission_id.strip():
            errors.append("mission_id es requerido")
        if not mission.objective or not mission.objective.strip():
            errors.append("objective es requerido")
        if not mission.scope or not mission.scope.strip():
            errors.append("scope es requerido")
        if mission.max_attempts < 1 or mission.max_attempts > 10:
            errors.append("max_attempts debe estar entre 1 y 10")
        if mission.timeout_seconds < 10 or mission.timeout_seconds > 3600:
            errors.append("timeout_seconds debe estar entre 10 y 3600")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "mission_id": mission.mission_id,
        }

    def validate_budget(self, budget: Dict[str, Any]) -> Dict[str, Any]:
        errors: List[str] = []
        max_time = budget.get("max_execution_seconds", 0)
        max_mem = budget.get("max_memory_mb", 0)

        if max_time < 10 or max_time > 3600:
            errors.append("max_execution_seconds debe estar entre 10 y 3600")
        if max_mem < 64 or max_mem > 1024:
            errors.append("max_memory_mb debe estar entre 64 y 1024")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
        }

    # ----- Preparación -----
    def prepare(self, mission: MissionSpec) -> str:
        """Prepara una misión para ejecución. No la ejecuta aún."""
        validation = self.validate_mission(mission)
        if not validation["valid"]:
            raise ValueError(f"Misión inválida: {validation['errors']}")

        budget_validation = self.validate_budget(mission.resource_budget)
        if not budget_validation["valid"]:
            raise ValueError(f"Presupuesto inválido: {budget_validation['errors']}")

        self.missions[mission.mission_id] = mission
        return mission.mission_id

    # ----- Ejecución (simulada) -----
    def execute(self, task_id: str) -> WorkerResult:
        """Ejecuta una misión simulada. No realiza operaciones remotas."""
        mission = self.missions.get(task_id)
        if mission is None:
            raise ValueError(f"Misión no encontrada: {task_id}")

        if task_id in self.cancelled:
            return WorkerResult(
                task_id=task_id,
                status="rejected",
                artifact_sha256=None,
                findings=["Tarea cancelada antes de ejecutar"],
                verdict="reject",
                artifacts=[],
                execution_time_seconds=0.0,
                worker_id=self.worker_id,
            )

        start = datetime.now(timezone.utc)

        # Simulación: crear un artifacto sintético
        artifact_content = f"Resultado de misión: {mission.objective}".encode("utf-8")
        artifact_sha256 = hashlib.sha256(artifact_content).hexdigest()

        # Simular verificación independiente
        findings: List[str] = []
        verdict = "accept"

        if mission.acceptance_criteria:
            for criterion in mission.acceptance_criteria:
                if not criterion:
                    findings.append("Criterio de aceptación vacío")
                    verdict = "reject"
                else:
                    findings.append(f"Criterio verificado: {criterion[:50]}...")

        if verdict == "accept":
            findings.append("Tarea completada exitosamente")

        end = datetime.now(timezone.utc)
        exec_time = (end - start).total_seconds()

        result = WorkerResult(
            task_id=task_id,
            status="completed",
            artifact_sha256=artifact_sha256,
            findings=findings,
            verdict=verdict,
            artifacts=[f"artifact_{task_id}.txt"],
            execution_time_seconds=round(exec_time, 3),
            worker_id=self.worker_id,
        )

        self.results[task_id] = result
        return result

    # ----- Cancelación -----
    def cancel(self, task_id: str) -> bool:
        if task_id in self.missions:
            self.cancelled.add(task_id)
            return True
        return False

    # ----- Evidencia -----
    def collect_evidence(self, task_id: str) -> Dict[str, Any]:
        mission = self.missions.get(task_id)
        result = self.results.get(task_id)

        return {
            "task_id": task_id,
            "mission": mission.to_dict() if mission else None,
            "result": result.to_dict() if result else None,
            "collected_at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
        }

    # ----- Health -----
    def health(self) -> HealthStatus:
        checks = {
            "adapter_initialized": True,
            "worker_id_assigned": bool(self.worker_id),
            "missions_registered": len(self.missions) >= 0,
        }
        all_ok = all(checks.values())

        return HealthStatus(
            status="ok" if all_ok else "degraded",
            checks=checks,
            message="Adapter listo para ejecución local" if all_ok else "Adapter con problemas",
        )

    # ----- Utilidades -----
    def list_missions(self) -> List[str]:
        return list(self.missions.keys())

    def list_results(self) -> List[str]:
        return list(self.results.keys())

    def get_result(self, task_id: str) -> Optional[WorkerResult]:
        return self.results.get(task_id)


# ============================================================================
# TESTS DE CONTRATO
# ============================================================================

def test_describe_capabilities() -> None:
    """Prueba que describe_capabilities devuelve la estructura esperada."""
    adapter = WorkerAdapterFixture()
    caps = adapter.describe_capabilities()

    assert caps["name"] == "github-actions-worker-adapter-fixture"
    assert caps["worker_id"].startswith("worker-")
    assert caps["worker_type"] == "github-actions"
    assert caps["supports_dispatch"] is True
    assert caps["supports_poll"] is True
    assert caps["supports_fetch_artifact"] is True
    assert caps["supports_build_receipt"] is True
    assert caps["supports_cancel"] is True
    assert caps["supports_collect_evidence"] is True
    assert caps["supports_health"] is True
    assert caps["max_concurrent_tasks"] == 1
    assert caps["timeout_default_seconds"] == 300
    assert caps["max_retries"] == 3
    assert caps["idempotent_by_mission_id"] is True
    assert caps["external_side_effects"] is False
    assert caps["requires_credentials"] is False
    print("  [OK] test_describe_capabilities")


def test_validate_mission_valid() -> None:
    """Prueba validación de misión válida."""
    adapter = WorkerAdapterFixture()
    mission = MissionSpec(
        mission_id="test-001",
        objective="Verificar integridad de archivos",
        scope="Validar SHA-256 de archivos listados",
        resource_budget={"max_execution_seconds": 60, "max_memory_mb": 128},
        max_attempts=3,
        timeout_seconds=60,
        acceptance_criteria=["Hash de cada archivo coincide"],
        expected_evidence=["receipt JSON"],
        stop_conditions=["Hash mismatch"],
        delegation_depth=1,
    )
    result = adapter.validate_mission(mission)
    assert result["valid"] is True
    assert result["errors"] == []
    assert result["mission_id"] == "test-001"
    print("  [OK] test_validate_mission_valid")


def test_validate_mission_invalid() -> None:
    """Prueba validación de misión inválida."""
    adapter = WorkerAdapterFixture()
    mission = MissionSpec(
        mission_id="",
        objective="",
        scope="",
        resource_budget={"max_execution_seconds": 30, "max_memory_mb": 64},
        max_attempts=1,
        timeout_seconds=10,
        acceptance_criteria=[],
        expected_evidence=[],
        stop_conditions=[],
        delegation_depth=1,
    )
    result = adapter.validate_mission(mission)
    assert result["valid"] is False
    assert len(result["errors"]) > 0
    print("  [OK] test_validate_mission_invalid")


def test_prepare_and_execute() -> None:
    """Prueba preparación y ejecución de una misión."""
    adapter = WorkerAdapterFixture()
    mission = MissionSpec(
        mission_id="test-prep-001",
        objective="Probar preparación y ejecución",
        scope="Validar flujo completo de preparación y ejecución",
        resource_budget={"max_execution_seconds": 30, "max_memory_mb": 64},
        max_attempts=2,
        timeout_seconds=30,
        acceptance_criteria=["Tarea ejecutada exitosamente"],
        expected_evidence=["artifact generado"],
        stop_conditions=["Error en ejecución"],
        delegation_depth=1,
    )

    task_id = adapter.prepare(mission)
    assert task_id == "test-prep-001"

    result = adapter.execute(task_id)
    assert result.task_id == task_id
    assert result.status == "completed"
    assert result.artifact_sha256 is not None
    assert result.verdict == "accept"
    assert len(result.artifacts) > 0
    assert result.execution_time_seconds >= 0
    print("  [OK] test_prepare_and_execute")


def test_cancel() -> None:
    """Prueba cancelación de tarea."""
    adapter = WorkerAdapterFixture()
    mission = MissionSpec(
        mission_id="test-cancel-001",
        objective="Tarea para cancelar",
        scope="Probar cancelación",
        resource_budget={"max_execution_seconds": 30, "max_memory_mb": 64},
        max_attempts=1,
        timeout_seconds=10,
        acceptance_criteria=[],
        expected_evidence=[],
        stop_conditions=["Cancelación"],
        delegation_depth=1,
    )

    adapter.prepare(mission)
    result = adapter.cancel("test-cancel-001")
    assert result is True

    # Ejecutar después de cancelar debe devolver rechazado
    result = adapter.execute("test-cancel-001")
    assert result.status == "rejected"
    assert result.verdict == "reject"
    print("  [OK] test_cancel")


def test_collect_evidence() -> None:
    """Prueba recolección de evidencia."""
    adapter = WorkerAdapterFixture()
    mission = MissionSpec(
        mission_id="test-evidence-001",
        objective="Recolectar evidencia",
        scope="Probar recolección",
        resource_budget={"max_execution_seconds": 30, "max_memory_mb": 64},
        max_attempts=1,
        timeout_seconds=10,
        acceptance_criteria=["Evidencia recolectada"],
        expected_evidence=["artifact"],
        stop_conditions=["Error"],
        delegation_depth=1,
    )

    adapter.prepare(mission)
    adapter.execute("test-evidence-001")
    evidence = adapter.collect_evidence("test-evidence-001")

    assert evidence["task_id"] == "test-evidence-001"
    assert evidence["mission"] is not None
    assert evidence["result"] is not None
    assert evidence["result"]["status"] == "completed"
    assert "collected_at" in evidence
    print("  [OK] test_collect_evidence")


def test_health() -> None:
    """Prueba health check."""
    adapter = WorkerAdapterFixture()
    health = adapter.health()
    assert health.status == "ok"
    assert health.checks["adapter_initialized"] is True
    assert health.checks["worker_id_assigned"] is True
    assert health.checks["missions_registered"] is True
    print("  [OK] test_health")


def test_idempotency() -> None:
    """Prueba idempotencia de preparación."""
    adapter = WorkerAdapterFixture()
    mission = MissionSpec(
        mission_id="test-idem-001",
        objective="Prueba idempotencia",
        scope="Probar idempotencia",
        resource_budget={"max_execution_seconds": 30, "max_memory_mb": 64},
        max_attempts=1,
        timeout_seconds=10,
        acceptance_criteria=[],
        expected_evidence=[],
        stop_conditions=[],
        delegation_depth=1,
    )

    id1 = adapter.prepare(mission)
    id2 = adapter.prepare(mission)
    assert id1 == id2
    print("  [OK] test_idempotency")


def run_all_tests() -> None:
    test_describe_capabilities()
    test_validate_mission_valid()
    test_validate_mission_invalid()
    test_prepare_and_execute()
    test_cancel()
    test_collect_evidence()
    test_health()
    test_idempotency()
    print("\nTodos los tests de contrato del Worker Adapter pasaron.")


if __name__ == "__main__":
    print("=== WORKER ADAPTER FIXTURE - TESTS DE CONTRATO ===")
    run_all_tests()
    print("\nTodos los tests pasaron exitosamente.")
