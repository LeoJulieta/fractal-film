# scripts/dag_transfer_g2.py
# Frente G2 - Reparación del DAG original
# Transfiere la corrección de dag_prototype_repaired.py al original dag_prototype.py
# DE FORMA CONTROLADA: sin modificar el original aún, solo prepara y documenta.
# 100% local, offline, sin red, sin credenciales.

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

CHECKOUT_ROOT = Path("C:/Users/Usuario/Documents/Proyecto predeterminado/fractal-film")
SCRIPTS_DIR = CHECKOUT_ROOT / "scripts"

ORIGINAL_PATH = SCRIPTS_DIR / "dag_prototype.py"
REPAIRED_PATH = SCRIPTS_DIR / "dag_prototype_repaired.py"
TRANSFER_STATE_DIR = CHECKOUT_ROOT / ".dag_transfer_g2_state"
TRANSFER_STATE_DIR.mkdir(parents=True, exist_ok=True)

TRANSFER_LOG = TRANSFER_STATE_DIR / "transfer_log.jsonl"
BACKUP_DIR = TRANSFER_STATE_DIR / "backups"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def log_event(event_type: str, details: Dict[str, Any]) -> None:
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
        "event_type": event_type,
        "details": details,
    }
    with open(TRANSFER_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def snapshot_state() -> Dict[str, Any]:
    """Captura el estado actual de los archivos DAG para el preflight."""
    state = {}
    for name, path in [("dag_prototype.py", ORIGINAL_PATH), ("dag_prototype_repaired.py", REPAIRED_PATH)]:
        if path.exists():
            state[name] = {
                "exists": True,
                "sha256": sha256_file(path),
                "size": path.stat().st_size,
                "modified_at": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
            }
        else:
            state[name] = {"exists": False}
    return state


def compute_diff(original_content: str, repaired_content: str) -> Dict[str, Any]:
    """Computa una comparación simple de diferencias entre el original y el reparado."""
    orig_lines = original_content.splitlines(keepends=True)
    repaired_lines = repaired_content.splitlines(keepends=True)

    diff_lines = []
    max_len = max(len(orig_lines), len(repaired_lines))
    for i in range(max_len):
        o = orig_lines[i] if i < len(orig_lines) else None
        r = repaired_lines[i] if i < len(repaired_lines) else None
        if o != r:
            diff_lines.append({"line": i + 1, "original": o, "repaired": r})

    return {
        "original_lines": len(orig_lines),
        "repaired_lines": len(repaired_lines),
        "diff_count": len(diff_lines),
        "diffs": diff_lines[:50],  # Primeros 50 para no saturar
    }


def main():
    print("=" * 70)
    print("DIRECTIVA G - FASE G2: Reparación del DAG (Transferencia Controlada)")
    print("=" * 70)

    # --- Preflight ---
    print("\n--- Preflight ---")
    if not ORIGINAL_PATH.exists():
        print(f"ERROR: El archivo original no existe: {ORIGINAL_PATH}")
        return 1
    if not REPAIRED_PATH.exists():
        print(f"ERROR: El archivo reparado no existe: {REPAIRED_PATH}")
        return 1

    orig_sha = sha256_file(ORIGINAL_PATH)
    rep_sha = sha256_file(REPAIRED_PATH)

    print(f"Original:  {ORIGINAL_PATH}")
    print(f"  SHA-256: {orig_sha}")
    print(f"Reparado:  {REPAIRED_PATH}")
    print(f"  SHA-256: {rep_sha}")
    print(f"¿Son idénticos?: {orig_sha == rep_sha}")
    print()

    # Crear respaldo del original
    backup_path = BACKUP_DIR / f"dag_prototype_backup_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.py"
    shutil.copy2(ORIGINAL_PATH, backup_path)
    backup_sha = sha256_file(backup_path)
    print(f"\nBackup creado: {backup_path}")
    print(f"SHA-256 backup: {backup_sha}")
    print(f"Backup == Original: {backup_sha == orig_sha}")

    # Calcular diff
    orig_content = read_text(ORIGINAL_PATH)
    rep_content = read_text(REPAIRED_PATH)
    diff = compute_diff(orig_content, rep_content)

    print(f"\n--- Diff Resumen ---")
    print(f"Líneas original: {diff['original_lines']}")
    print(f"Líneas reparado: {diff['repaired_lines']}")
    print(f"Diferencias: {diff['diff_count']}")
    print(f"Primeras 50 diferencias mostradas.")

    # Guardar estado de preflight
    preflight_state = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
        "original_path": str(ORIGINAL_PATH),
        "repaired_path": str(REPAIRED_PATH),
        "backup_path": str(backup_path),
        "original_sha256": orig_sha,
        "repaired_sha256": rep_sha,
        "backup_sha256": backup_sha,
        "diff_summary": {
            "original_lines": diff["original_lines"],
            "repaired_lines": diff["repaired_lines"],
            "diff_count": diff["diff_count"],
        },
    }

    preflight_path = TRANSFER_STATE_DIR / "preflight_state.json"
    with open(preflight_path, "w", encoding="utf-8") as f:
        json.dump(preflight_state, f, indent=2, ensure_ascii=False)

    print(f"\nPreflight guardado en: {preflight_path}")
    print("\nPara aplicar la transferencia (sobrescribir original), se requiere autorización explícita.")
    print("Este script solo prepara y documenta; NO modifica el original todavía.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
