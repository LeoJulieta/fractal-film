# dag_prototype_repaired.py
# Versión reparada del DAG para el Frente F1 de la Directiva Continued_2026-11-30
# Corrige defecto de recuperación de tareas INTERRUPTED
# Sin modificar el archivo original dag_prototype.py

from __future__ import annotations

import hashlib
import json
import os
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
MAX_RECOVERIES = 3  # Nuevo: límite de recuperaciones por tarea
STATE_DIR_NAME = "dag_state_repaired"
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

# TERMINAL_STATES: estados desde los que NO se puede salir
# INTERRUPTED ya NO es terminal porque se puede recuperar con recover()
TERMINAL_STATES = frozenset({ACCEPTED, FAILED})
# ESTADOS_TERMINALES_NO_RECUPERABLES: estados que NO se pueden interrumpir ni recuperar
TERMINAL_AND_NON_RECOVERABLE = frozenset({ACCEPTED, FAILED})
# ESTADOS_INTERRUPTIBLES: estados desde los que se puede interrumpir
INTERRUPTIBLE_STATES = frozenset({CLAIMED, STARTED, ATTEMPTED})
# ESTADOS_RECUPERABLES: estados desde los que se puede recuperar a ENQUEUED
RECOVERABLE_STATES = frozenset({INTERRUPTED})

FORWARD_TRANSITIONS: Dict[str, Set[str]] = {
    ENQUEUED: {CLAIMED, FAILED, INTERRUPTED},
    CLAIMED: {STARTED, FAILED, INTERRUPTED, RECOVERED},
    STARTED: {ATTEMPTED, FAILED, INTERRUPTED, RECOVERED},
    ATTEMPTED: {COMPLETED, FAILED, INTERRUPTED, RECOVERED},
    COMPLETED: {VERIFIED, FAILED},  # Ya no permite INTERRUPTED
    VERIFIED: {ACCEPTED, FAILED},   # Ya no permite INTERRUPTED
    ACCEPTED: set(),
    FAILED: set(),
    INTERRUPTED: {ENQUEUED},  # Solo puede volver a ENQUEUED vía recover()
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
    # --- Campos nuevos para recuperación ---
    recovery_count: int = 0
    max_recoveries: int = MAX_RECOVERIES
    last_interrupt_reason: Optional[str] = None
    last_interrupt_at: Optional[str] = None
    last_recover_at: Optional[str] = None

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
# DAG ENGINE REPARADO
# ============================================================================

class DagEngine:
    """Motor de cola de tareas recursiva, 100% offline y local.
    
    Corregido en Fase F (Directiva F1):
    - INTERRUPTED ya no es estado terminal (se puede recuperar)
    - COMPLETED y VERIFIED ya no son interrumpibles
    - recover() limpia result_sha256 y resetea attempts de forma controlada
    - Límite de recuperaciones (max_recoveries)
    - Validación de que no se dupliquen resultados tras recuperación
    """

    def __init__(self, state_dir: str, reset: bool = False):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.tasks_file = self.state_dir / "tasks.json"
        self.events_file = self.state_dir / LOG_FILE_NAME
        self.tasks: Dict[str, TaskNode] = {}
        self.events: List[DAGEvent] = []
        self.sequence = 0
        if reset:
            self._clear_state()
        self._load()

    # ----- Persistencia -----
    def _clear_state(self) -> None:
        """Borra todo el estado existente para iniciar limpio."""
        if self.tasks_file.exists():
            self.tasks_file.unlink()
        if self.events_file.exists():
            self.events_file.unlink()

    def _load(self) -> None:
        if self.tasks_file.exists():
            try:
                data = json.loads(self.tasks_file.read_text(encoding="utf-8"))
                self.tasks = {k: TaskNode.from_dict(v) for k, v in data.get("tasks", {}).items()}
                self.sequence = data.get("sequence", 0)
                if self.events_file.exists():
                    for line in self.events_file.read_text(encoding="utf-8").splitlines():
                        if line.strip():
                            ed = json.loads(line)
                            self.events.append(DAGEvent(**ed))
                            self.sequence = max(self.sequence, ed.get("sequence", 0))
            except Exception:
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
        if parent_id is not None and parent_id in self.tasks:
            parent_depth = self.tasks[parent_id].depth
            if parent_depth + 1 > MAX_DEPTH:
                raise ValueError(f"Profundidad máxima excedida ({MAX_DEPTH}) para tarea hija de {parent_id}")
        else:
            parent_depth = -1

        deps = depends_on or []
        for dep in deps:
            if dep not in self.tasks:
                raise ValueError(f"Dependencia no encontrada: {dep}")

        fp = self._fingerprint(task_text, idempotency_key)
        for existing in self.tasks.values():
            if existing.fingerprint == fp:
                return existing.task_id

        if len(self.tasks) >= MAX_TASKS_TOTAL:
            raise ValueError(f"Límite total de tareas alcanzado ({MAX_TASKS_TOTAL})")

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
        """Transición de estado interruptible -> INTERRUPTED.
        
        Solo se puede interrumpir tareas en estados CLAIMED, STARTED, ATTEMPTED.
        No se puede interrumpir tareas ya completadas, verificadas o aceptadas.
        """
        node = self.tasks.get(task_id)
        if node is None:
            return False
        if node.status not in INTERRUPTIBLE_STATES:
            return False
        node.status = INTERRUPTED
        node.error = reason
        node.last_interrupt_reason = reason
        node.last_interrupt_at = self._utc_now()
        node.updated_at = self._utc_now()
        self._append_event(task_id, "task.interrupted", {"reason": reason})
        self._save()
        return True

    def recover(self, task_id: str) -> bool:
        """Transición INTERRUPTED -> ENQUEUED (reclamable nuevamente).
        
        Reglas de recuperación:
        - Solo se puede recuperar desde INTERRUPTED
        - Límite de recuperaciones (max_recoveries)
        - Al recuperar, se limpia result_sha256 para evitar duplicados
        - Se resetea attempts a 0 para permitir nuevos intentos
        - Se registra el motivo de la interrupción previa
        """
        node = self.tasks.get(task_id)
        if node is None or node.status != INTERRUPTED:
            return False
        if node.recovery_count >= node.max_recoveries:
            return False
        
        node.status = ENQUEUED
        node.recovery_count += 1
        node.last_recover_at = self._utc_now()
        # Limpiar resultado previo para evitar duplicados
        node.result_sha256 = None
        node.error = None
        node.attempts = 0  # Resetear intentos para nuevo ciclo
        node.updated_at = self._utc_now()
        self._append_event(task_id, "task.recovered", {
            "reason": node.last_interrupt_reason,
            "recovery_count": node.recovery_count,
        })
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
        """Devuelve tareas ENQUEUED cuyas dependencias están todas en estado DONE."""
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

    def validate_invariants(self) -> List[str]:
        """Valida invariantes del DAG: no hay tareas duplicadas, no hay ciclos, etc."""
        errors = []
        # Verificar que no haya tareas en estado inconsistente
        for tid, node in self.tasks.items():
            if node.status not in {ENQUEUED, CLAIMED, STARTED, ATTEMPTED, COMPLETED, VERIFIED, ACCEPTED, FAILED, INTERRUPTED, RECOVERED}:
                errors.append(f"Tarea {tid} tiene estado inválido: {node.status}")
            # Verificar que tareas completadas no tengan error
            if node.status == COMPLETED and node.error:
                errors.append(f"Tarea {tid} está COMPLETED pero tiene error: {node.error}")
            # Verificar que tareas aceptadas no tengan hallazgos
            if node.status == ACCEPTED and node.verification_notes:
                errors.append(f"Tarea {tid} está ACCEPTED pero tiene hallazgos: {node.verification_notes}")
        return errors


# ============================================================================
# EJEMPLO DE USO Y TESTS OFFLINE
# ============================================================================

def demo_pipeline() -> DagEngine:
    """Ejecuta una demostración sintética del DAG."""
    engine = DagEngine(state_dir=os.path.join(os.getcwd(), ".dag_demo_state_repaired"))

    root = engine.enqueue(
        task_text="Verificar integridad de archivos del proyecto",
        idempotency_key="root-integrity-001",
        max_attempts=3,
        acceptance_criteria=["SHA-256 de cada archivo coincide con expected", "No hay archivos faltantes"],
    )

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


def test_interrupt_and_recover() -> None:
    """Prueba interrupt y recover con el DAG reparado."""
    engine = DagEngine(state_dir=os.path.join(os.getcwd(), ".dag_demo_state_interrupt_repaired"), reset=True)
    t = engine.enqueue("Tarea para interrumpir", idempotency_key="interrupt-1")
    engine.claim(t, worker_id="w1")
    engine.start(t, worker_id="w1")
    engine.interrupt(t, reason="Usuario solicitó parada")
    node = engine.get(t)
    assert node.status == INTERRUPTED, f"Esperaba INTERRUPTED, obtuvo {node.status}"
    engine.recover(t)
    node = engine.get(t)
    assert node.status == ENQUEUED, f"Esperaba ENQUEUED tras recover, obtuvo {node.status}"
    assert node.recovery_count == 1, f"Esperaba recovery_count=1, obtuvo {node.recovery_count}"
    assert node.result_sha256 is None, f"Esperaba result_sha256=None tras recuperación, obtuvo {node.result_sha256}"
    print("  [OK] test_interrupt_and_recover")


def test_recover_twice_max_limit() -> None:
    """Prueba que no se puede recuperar más de max_recoveries veces."""
    engine = DagEngine(state_dir=os.path.join(os.getcwd(), ".dag_demo_state_recover_limit"))
    t = engine.enqueue("Tarea con múltiples interrupciones", idempotency_key="recover-limit")
    engine.claim(t, worker_id="w1")
    engine.start(t, worker_id="w1")
    engine.interrupt(t, reason="Interrupción 1")
    engine.recover(t)
    engine.claim(t, worker_id="w1")
    engine.start(t, worker_id="w1")
    engine.interrupt(t, reason="Interrupción 2")
    engine.recover(t)
    engine.claim(t, worker_id="w1")
    engine.start(t, worker_id="w1")
    engine.interrupt(t, reason="Interrupción 3")
    engine.recover(t)
    # Tercer intento de recuperación debería fallar (máximo 3)
    engine.claim(t, worker_id="w1")
    engine.start(t, worker_id="w1")
    engine.interrupt(t, reason="Interrupción 4")
    result = engine.recover(t)
    assert result is False, f"Esperaba False (límite alcanzado), obtuvo True"
    node = engine.get(t)
    assert node.status == INTERRUPTED, f"Esperaba INTERRUPTED tras límite, obtuvo {node.status}"
    print("  [OK] test_recover_twice_max_limit")


def test_recover_completed_task_rejected() -> None:
    """Prueba que no se puede recuperar una tarea ya COMPLETED."""
    engine = DagEngine(state_dir=os.path.join(os.getcwd(), ".dag_demo_state_recover_complete"))
    t = engine.enqueue("Tarea para completar", idempotency_key="recover-complete")
    engine.claim(t, worker_id="w1")
    engine.start(t, worker_id="w1")
    engine.attempt(t, worker_id="w1")
    engine.complete(t, result_sha256="hash-complete", worker_id="w1")
    node = engine.get(t)
    assert node.status == COMPLETED
    result = engine.recover(t)
    assert result is False, f"Esperaba False (no se puede recuperar COMPLETED), obtuvo True"
    node = engine.get(t)
    assert node.status == COMPLETED, f"Esperaba COMPLETED tras intento de recovery, obtuvo {node.status}"
    print("  [OK] test_recover_completed_task_rejected")


def test_no_duplicate_results_after_recover() -> None:
    """Prueba que no hay duplicados de resultado tras recuperación.
    
    Escenario:
    1. Crear tarea y ponerla en ATTEMPTED
    2. Interrumpir (INTERRUPTED)
    3. Recuperar (ENQUEUED, result_sha256 se limpia)
    4. Completar con hash nuevo
    5. Verificar que el hash es el nuevo, no el original
    """
    engine = DagEngine(state_dir=os.path.join(os.getcwd(), ".dag_demo_state_no_dup"), reset=True)
    t = engine.enqueue("Tarea para verificar sin duplicados", idempotency_key="no-dup-1")
    engine.claim(t, worker_id="w1")
    engine.start(t, worker_id="w1")
    engine.attempt(t, worker_id="w1")
    # Interrumpir mientras está en ATTEMPTED
    engine.interrupt(t, reason="Interrupción para probar duplicados")
    node = engine.get(t)
    assert node.status == INTERRUPTED, f"Esperaba INTERRUPTED, obtuvo {node.status}"
    # Recuperar
    engine.recover(t)
    node = engine.get(t)
    assert node.status == ENQUEUED, f"Esperaba ENQUEUED tras recover, obtuvo {node.status}"
    assert node.result_sha256 is None, f"Esperaba result_sha256=None tras recuperación, obtuvo {node.result_sha256}"
    # Volver a completar con hash diferente
    engine.claim(t, worker_id="w1")
    engine.start(t, worker_id="w1")
    engine.attempt(t, worker_id="w1")
    engine.complete(t, result_sha256="hash-nuevo", worker_id="w1")
    node = engine.get(t)
    assert node.result_sha256 == "hash-nuevo", f"Esperaba hash-nuevo, obtuvo {node.result_sha256}"
    assert node.recovery_count == 1
    print("  [OK] test_no_duplicate_results_after_recover")


def run_all_tests() -> None:
    test_interrupt_and_recover()
    test_recover_twice_max_limit()
    test_recover_completed_task_rejected()
    test_no_duplicate_results_after_recover()
    print("\nTodos los tests de reparación DAG pasaron.")


if __name__ == "__main__":
    print("=== DAG REPARADO - PRUEBAS DE REGRESIÓN ===")
    run_all_tests()
    print("\nPruebas completadas exitosamente.")
