# Prototipo DAG Offline - Cola de Tareas Recursiva
# Fase B de la Directiva CONTINUACION_BRIDGE_OUTPUTS_REALES_2026-11-30
# Diseñado para ejecución 100% local, offline, sin red, sin credenciales.
# Autor: OpenCode (agente local)
# Fecha: 2026-11-30

from __future__ import annotations

import hashlib
import json
import os
import sys
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set


# ============================================================================
# CONSTANTES Y LÍMITES
# ============================================================================

MAX_ATTEMPTS = 3
MAX_DEPTH = 5
MAX_TASKS_TOTAL = 100
MAX_TASKS_PER_LEVEL = 10
TIMEOUT_SECONDS = 300
STATE_DIR_NAME = "dag_state"
LOG_FILE_NAME = "dag_events.jsonl"


# ============================================================================
# ESTADOS DE TAREA
# ============================================================================

ENQUEUED = "enqueued"
CLAIMED = "claimed"
STARTED = "started"
ATTEMPTED = "attempted"
COMPLETED = "completed"
VERIFIED = "verified"
ACCEPTED = "accepted"
FAILED = "failed"
INTERRUPTED = "interrupted"
RECOVERED = "recovered"

TERMINAL_STATES = frozenset({ACCEPTED, FAILED, INTERRUPTED})
DONE_STATES = frozenset({COMPLETED, VERIFIED, ACCEPTED, FAILED, INTERRUPTED, RECOVERED})

FORWARD_TRANSITIONS: Dict[str, Set[str]] = {
    ENQUEUED: {CLAIMED, FAILED, INTERRUPTED},
    CLAIMED: {STARTED, FAILED, INTERRUPTED, RECOVERED},
    STARTED: {ATTEMPTED, FAILED, INTERRUPTED, RECOVERED},
    ATTEMPTED: {COMPLETED, FAILED, INTERRUPTED, RECOVERED},
    COMPLETED: {VERIFIED, FAILED, INTERRUPTED},
    VERIFIED: {ACCEPTED, FAILED, INTERRUPTED},
    ACCEPTED: set(),
    FAILED: set(),
    INTERRUPTED: set(),
    RECOVERED: {ENQUEUED},
}

# ============================================================================
# MODELOS DE DATOS
# ============================================================================

@dataclass
class TaskNode:
    task_id: str
    title: str
    description: str
    parent_id: Optional[str]
    depth: int
    status: str = ENQUEUED
    attempts: int = 0
    max_attempts: int = MAX_ATTEMPTS
    depends_on: List[str] = field(default_factory=list)
    children_ids: List[str] = field(default_factory=list)
    idempotency_key: Optional[str] = None
    fingerprint: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    result_sha256: Optional[str] = None
    error: Optional[str] = None
    acceptance_criteria: List[str] = field(default_factory=list)
    verification_notes: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "TaskNode":
        return cls(**d)


@dataclass
class DAGEvent:
    sequence: int
    task_id: str
    event: str
    occurred_at: str
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ============================================================================
# DAG ENGINE
# ============================================================================

class DagEngine:
    """Motor de cola de tareas recursiva, 100% offline y local."""

    def __init__(self, state_dir: str):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.tasks_file = self.state_dir / "tasks.json"
        self.events_file = self.state_dir / LOG_FILE_NAME
        self.tasks: Dict[str, TaskNode] = {}
        self.events: List[DAGEvent] = []
        self.sequence = 0
        self._load()

    # ----- Persistencia -----
    def _load(self) -> None:
        if self.tasks_file.exists():
            try:
                data = json.loads(self.tasks_file.read_text(encoding="utf-8"))
                self.tasks = {k: TaskNode.from_dict(v) for k, v in data.get("tasks", {}).items()}
                self.sequence = data.get("sequence", 0)
                # Cargar eventos si existen
                if self.events_file.exists():
                    for line in self.events_file.read_text(encoding="utf-8").splitlines():
                        if line.strip():
                            ed = json.loads(line)
                            self.events.append(DAGEvent(**ed))
                            self.sequence = max(self.sequence, ed.get("sequence", 0))
            except Exception:
                # Si hay corrupción, iniciar vacío
                self.tasks = {}
                self.events = []
                self.sequence = 0

    def _save(self) -> None:
        data = {
            "tasks": {k: v.to_dict() for k, v in self.tasks.items()},
            "sequence": self.sequence,
        }
        self.tasks_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def _append_event(self, task_id: str, event: str, details: Optional[Dict[str, Any]] = None) -> DAGEvent:
        self.sequence += 1
        ev = DAGEvent(
            sequence=self.sequence,
            task_id=task_id,
            event=event,
            occurred_at=datetime.now(timezone.utc).isoformat(timespec="microseconds"),
            details=details or {},
        )
        self.events.append(ev)
        with open(self.events_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(ev.to_dict(), ensure_ascii=False) + "\n")
        self._save()
        return ev

    # ----- Utilidades -----
    @staticmethod
    def _utc_now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="microseconds")

    @staticmethod
    def _fingerprint(task_text: str, idempotency_key: Optional[str] = None) -> str:
        payload = task_text.encode("utf-8")
        if idempotency_key:
            payload += b"|" + idempotency_key.encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def _idempotency_key_from(self, task_text: str, idempotency_key: Optional[str]) -> str:
        return hashlib.sha256((task_text + "|" + (idempotency_key or "")).encode("utf-8")).hexdigest()

    # ----- API pública -----

    def enqueue(
        self,
        task_text: str,
        parent_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        depends_on: Optional[List[str]] = None,
        max_attempts: int = MAX_ATTEMPTS,
        acceptance_criteria: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Registra una nueva tarea. Devuelve task_id. Idempotente por idempotency_key."""
        # Validar profundidad
        if parent_id is not None and parent_id in self.tasks:
            parent_depth = self.tasks[parent_id].depth
            if parent_depth + 1 > MAX_DEPTH:
                raise ValueError(f"Profundidad máxima excedida ({MAX_DEPTH}) para tarea hija de {parent_id}")
        else:
            parent_depth = -1

        # Validar dependencias
        deps = depends_on or []
        for dep in deps:
            if dep not in self.tasks:
                raise ValueError(f"Dependencia no encontrada: {dep}")

        # Idempotencia
        fp = self._fingerprint(task_text, idempotency_key)
        for existing in self.tasks.values():
            if existing.fingerprint == fp:
                return existing.task_id

        # Validar límite total
        if len(self.tasks) >= MAX_TASKS_TOTAL:
            raise ValueError(f"Límite total de tareas alcanzado ({MAX_TASKS_TOTAL})")

        # Validar hijos por nivel
        if parent_id is not None:
            parent = self.tasks[parent_id]
            if len(parent.children_ids) >= MAX_TASKS_PER_LEVEL:
                raise ValueError(f"Límite de hijos por nivel excedido ({MAX_TASKS_PER_LEVEL}) para {parent_id}")

        task_id = str(uuid.uuid4())
        now = self._utc_now()
        node = TaskNode(
            task_id=task_id,
            title=task_text[:80],
            description=task_text,
            parent_id=parent_id,
            depth=parent_depth + 1,
            idempotency_key=idempotency_key,
            fingerprint=fp,
            depends_on=deps,
            max_attempts=max_attempts,
            acceptance_criteria=acceptance_criteria or [],
            metadata=metadata or {},
            created_at=now,
            updated_at=now,
        )
        self.tasks[task_id] = node
        if parent_id is not None:
            self.tasks[parent_id].children_ids.append(task_id)
        self._append_event(task_id, "task.enqueued", {"depth": node.depth, "attempts": max_attempts})
        self._save()
        return task_id

    def claim(self, task_id: str, worker_id: str = "local") -> bool:
        """Reclama una tarea ENQUEUED. Transición atómica a CLAIMED."""
        node = self.tasks.get(task_id)
        if node is None:
            return False
        if node.status != ENQUEUED:
            return False
        node.status = CLAIMED
        node.attempts += 1
        node.updated_at = self._utc_now()
        self._append_event(task_id, "task.claimed", {"worker": worker_id, "attempt": node.attempts})
        self._save()
        return True

    def start(self, task_id: str, worker_id: str = "local") -> bool:
        """Transición CLAIMED -> STARTED."""
        node = self.tasks.get(task_id)
        if node is None or node.status != CLAIMED:
            return False
        node.status = STARTED
        node.updated_at = self._utc_now()
        self._append_event(task_id, "task.started", {"worker": worker_id})
        self._save()
        return True

    def attempt(self, task_id: str, worker_id: str = "local") -> bool:
        """Transición STARTED -> ATTEMPTED."""
        node = self.tasks.get(task_id)
        if node is None or node.status != STARTED:
            return False
        node.status = ATTEMPTED
        node.updated_at = self._utc_now()
        self._append_event(task_id, "task.attempted", {"worker": worker_id})
        self._save()
        return True

    def complete(
        self,
        task_id: str,
        result_sha256: str,
        worker_id: str = "local",
    ) -> bool:
        """Transición ATTEMPTED -> COMPLETED."""
        node = self.tasks.get(task_id)
        if node is None or node.status != ATTEMPTED:
            return False
        node.status = COMPLETED
        node.result_sha256 = result_sha256
        node.updated_at = self._utc_now()
        self._append_event(
            task_id,
            "task.completed",
            {"worker": worker_id, "result_sha256": result_sha256},
        )
        self._save()
        return True

    def verify(
        self,
        task_id: str,
        verdict: str,
        findings: Optional[List[str]] = None,
        verifier_sha256: Optional[str] = None,
    ) -> bool:
        """Transición COMPLETED -> VERIFIED. Fail-closed: ACCEPT no puede tener hallazgos."""
        node = self.tasks.get(task_id)
        if node is None or node.status != COMPLETED:
            return False
        if verdict not in {ACCEPTED, FAILED, INTERRUPTED}:
            raise ValueError(f"Veredicto inválido: {verdict}")
        if verdict == ACCEPTED and findings:
            raise ValueError("ACCEPTED no puede tener hallazgos sin resolver")
        node.status = VERIFIED
        node.verification_notes = findings or []
        node.updated_at = self._utc_now()
        self._append_event(
            task_id,
            "task.verified",
            {"verdict": verdict, "findings": findings or [], "verifier_sha256": verifier_sha256},
        )
        self._save()
        return True

    def accept(self, task_id: str) -> bool:
        """Transición VERIFIED -> ACCEPTED."""
        node = self.tasks.get(task_id)
        if node is None or node.status != VERIFIED:
            return False
        node.status = ACCEPTED
        node.updated_at = self._utc_now()
        self._append_event(task_id, "task.accepted", {})
        self._save()
        return True

    def fail(self, task_id: str, reason: str, retryable: bool = True) -> bool:
        """Registra fallo. Si retryable y quedan intentos, vuelve a ENQUEUED; si no, terminal FAILED."""
        node = self.tasks.get(task_id)
        if node is None or node.status not in {CLAIMED, STARTED, ATTEMPTED}:
            return False
        node.error = reason
        node.updated_at = self._utc_now()
        if retryable and node.attempts < node.max_attempts:
            node.status = ENQUEUED
            event = "task.retry_scheduled"
        else:
            node.status = FAILED
            event = "task.failed"
        self._append_event(task_id, event, {"reason": reason, "retryable": retryable, "attempts": node.attempts})
        self._save()
        return True

    def interrupt(self, task_id: str, reason: str = "interrupted") -> bool:
        """Transición cualquier estado no terminal -> INTERRUPTED."""
        node = self.tasks.get(task_id)
        if node is None or node.status in TERMINAL_STATES:
            return False
        node.status = INTERRUPTED
        node.error = reason
        node.updated_at = self._utc_now()
        self._append_event(task_id, "task.interrupted", {"reason": reason})
        self._save()
        return True

    def recover(self, task_id: str) -> bool:
        """Transición INTERRUPTED -> ENQUEUED (reclamable nuevamente)."""
        node = self.tasks.get(task_id)
        if node is None or node.status != INTERRUPTED:
            return False
        node.status = ENQUEUED
        node.updated_at = self._utc_now()
        self._append_event(task_id, "task.recovered", {})
        self._save()
        return True

    def get(self, task_id: str) -> Optional[TaskNode]:
        return self.tasks.get(task_id)

    def list_tasks(self, status: Optional[str] = None) -> List[TaskNode]:
        if status is None:
            return list(self.tasks.values())
        return [t for t in self.tasks.values() if t.status == status]

    def get_events(self, task_id: Optional[str] = None) -> List[DAGEvent]:
        if task_id is None:
            return self.events
        return [e for e in self.events if e.task_id == task_id]

    def health(self) -> Dict[str, Any]:
        counts = {s: 0 for s in [ENQUEUED, CLAIMED, STARTED, ATTEMPTED, COMPLETED, VERIFIED, ACCEPTED, FAILED, INTERRUPTED, RECOVERED]}
        for t in self.tasks.values():
            counts[t.status] += 1
        return {
            "total_tasks": len(self.tasks),
            "total_events": len(self.events),
            "by_status": counts,
            "max_depth_reached": max((t.depth for t in self.tasks.values()), default=0),
            "state_dir": str(self.state_dir),
        }

    def get_ready_tasks(self) -> List[TaskNode]:
        """Devuelve tareas ENQUEUED cuyas dependencias están todas en estado DONE (excepto ENQUEUED/CLAIMED/STARTED/ATTEMPTED)."""
        ready = []
        done_states = DONE_STATES - {ENQUEUED, CLAIMED, STARTED, ATTEMPTED}
        for t in self.tasks.values():
            if t.status != ENQUEUED:
                continue
            deps_ok = all(
                (self.tasks.get(d) is not None and self.tasks[d].status in done_states)
                for d in t.depends_on
            )
            if deps_ok:
                ready.append(t)
        return ready

    def get_descendants(self, task_id: str) -> List[str]:
        """Devuelve IDs de todos los descendientes de una tarea."""
        result = []
        queue = [task_id]
        while queue:
            current = queue.pop(0)
            node = self.tasks.get(current)
            if node:
                for child in node.children_ids:
                    result.append(child)
                    queue.append(child)
        return result

    def export_summary(self) -> Dict[str, Any]:
        return {
            "generated_at": self._utc_now(),
            "health": self.health(),
            "tasks": {k: v.to_dict() for k, v in self.tasks.items()},
            "events_count": len(self.events),
        }


# ============================================================================
# EJEMPLO DE USO Y TESTS OFFLINE
# ============================================================================

def demo_pipeline() -> DagEngine:
    """Ejecuta una demostración sintética del DAG."""
    engine = DagEngine(state_dir=os.path.join(os.getcwd(), ".dag_demo_state"))

    # Tarea raíz
    root = engine.enqueue(
        task_text="Verificar integridad de archivos del proyecto",
        idempotency_key="root-integrity-001",
        max_attempts=3,
        acceptance_criteria=["SHA-256 de cada archivo coincide con expected", "No hay archivos faltantes"],
    )

    # Subtareas
    sub1 = engine.enqueue(
        task_text="Calcular SHA-256 de swarm_registry.py",
        parent_id=root,
        idempotency_key="sub-hash-registry",
        depends_on=[root],
        max_attempts=2,
    )
    sub2 = engine.enqueue(
        task_text="Calcular SHA-256 de swarm_mission.py",
        parent_id=root,
        idempotency_key="sub-hash-mission",
        depends_on=[root],
        max_attempts=2,
    )

    # Ejecutar flujo
    engine.claim(root, worker_id="local-worker")
    engine.start(root, worker_id="local-worker")
    engine.attempt(root, worker_id="local-worker")
    engine.complete(root, result_sha256="abc123def456", worker_id="local-worker")
    engine.verify(root, verdict=ACCEPTED, findings=[], verifier_sha256="verifier-hash")
    engine.accept(root)

    engine.claim(sub1, worker_id="local-worker")
    engine.start(sub1, worker_id="local-worker")
    engine.attempt(sub1, worker_id="local-worker")
    engine.complete(sub1, result_sha256="hash-sub1", worker_id="local-worker")
    engine.verify(sub1, verdict=ACCEPTED, findings=[])
    engine.accept(sub1)

    engine.claim(sub2, worker_id="local-worker")
    engine.start(sub2, worker_id="local-worker")
    engine.attempt(sub2, worker_id="local-worker")
    engine.complete(sub2, result_sha256="hash-sub2", worker_id="local-worker")
    engine.verify(sub2, verdict=ACCEPTED, findings=[])
    engine.accept(sub2)

    return engine


def test_idempotency() -> None:
    """Prueba que enqueue con misma idempotency_key devuelve el mismo task_id."""
    engine = DagEngine(state_dir=os.path.join(os.getcwd(), ".dag_demo_state_idem"))
    t1 = engine.enqueue("Tarea test", idempotency_key="key-1")
    t2 = engine.enqueue("Tarea test", idempotency_key="key-1")
    assert t1 == t2, f"Idempotencia falló: {t1} != {t2}"
    assert len(engine.tasks) == 1, f"Debería haber 1 tarea, hay {len(engine.tasks)}"
    print("  [OK] test_idempotency")


def test_depth_limit() -> None:
    """Prueba que se respeta MAX_DEPTH."""
    engine = DagEngine(state_dir=os.path.join(os.getcwd(), ".dag_demo_state_depth"))
    t0 = engine.enqueue("Tarea raíz", idempotency_key="depth-root")
    t1 = engine.enqueue("Hijo 1", parent_id=t0, idempotency_key="depth-1")
    t2 = engine.enqueue("Hijo 2", parent_id=t1, idempotency_key="depth-2")
    t3 = engine.enqueue("Hijo 3", parent_id=t2, idempotency_key="depth-3")
    t4 = engine.enqueue("Hijo 4", parent_id=t3, idempotency_key="depth-4")
    t5 = engine.enqueue("Hijo 5", parent_id=t4, idempotency_key="depth-5")
    # Intentar crear hijo 6 (profundidad 6, excede MAX_DEPTH=5)
    try:
        engine.enqueue("Hijo 6", parent_id=t5, idempotency_key="depth-6")
        raise AssertionError("Debería haber fallado por profundidad máxima")
    except ValueError:
        pass  # Esperado
    print("  [OK] test_depth_limit")


def test_retry_and_fail() -> None:
    """Prueba retry y fail terminal."""
    engine = DagEngine(state_dir=os.path.join(os.getcwd(), ".dag_demo_state_retry"))
    t = engine.enqueue("Tarea con retry", idempotency_key="retry-1", max_attempts=2)
    engine.claim(t, worker_id="w1")
    engine.start(t, worker_id="w1")
    engine.attempt(t, worker_id="w1")
    # Fallo retryable (attempts=1 < max_attempts=2) -> vuelve a ENQUEUED
    engine.fail(t, reason="Error temporal", retryable=True)
    node = engine.get(t)
    assert node.status == ENQUEUED, f"Esperaba ENQUEUED, obtuvo {node.status}"
    # Segundo intento falla y no queda retry -> FAILED
    engine.claim(t, worker_id="w1")
    engine.start(t, worker_id="w1")
    engine.attempt(t, worker_id="w1")
    engine.fail(t, reason="Error definitivo", retryable=True)
    node = engine.get(t)
    assert node.status == FAILED, f"Esperaba FAILED, obtuvo {node.status}"
    print("  [OK] test_retry_and_fail")


def test_interrupt_and_recover() -> None:
    """Prueba interrupt y recover."""
    engine = DagEngine(state_dir=os.path.join(os.getcwd(), ".dag_demo_state_interrupt"))
    t = engine.enqueue("Tarea para interrumpir", idempotency_key="interrupt-1")
    engine.claim(t, worker_id="w1")
    engine.start(t, worker_id="w1")
    engine.interrupt(t, reason="Usuario solicitó parada")
    node = engine.get(t)
    assert node.status == INTERRUPTED, f"Esperaba INTERRUPTED, obtuvo {node.status}"
    engine.recover(t)
    node = engine.get(t)
    assert node.status == ENQUEUED, f"Esperaba ENQUEUED tras recover, obtuvo {node.status}"
    print("  [OK] test_interrupt_and_recover")


def test_duplicate_dependency_rejected() -> None:
    """Prueba que dependencia inexistente es rechazada."""
    engine = DagEngine(state_dir=os.path.join(os.getcwd(), ".dag_demo_state_dep"))
    try:
        engine.enqueue("Tarea con dep inexistente", depends_on=["no-existe"], idempotency_key="dep-1")
        raise AssertionError("Debería haber fallado por dependencia inexistente")
    except ValueError:
        pass
    print("  [OK] test_duplicate_dependency_rejected")


def run_all_tests() -> None:
    test_idempotency()
    test_depth_limit()
    test_retry_and_fail()
    test_interrupt_and_recover()
    test_duplicate_dependency_rejected()
    print("\nTodos los tests offline pasaron.")


if __name__ == "__main__":
    print("=== DEMO DAG OFFLINE ===")
    engine = demo_pipeline()
    print(f"Tareas creadas: {len(engine.tasks)}")
    print(f"Eventos: {len(engine.events)}")
    print(f"Salud: {engine.health()}")
    print("\n=== TESTS OFFLINE ===")
    run_all_tests()
    print("\nResumen exportado disponible en .dag_demo_state/tasks.json")
