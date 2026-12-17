"""
Profit Tracker — Registra cada intento de ganancia, ejecutado o no.
Permite llevar un control punta a punta de: cuánto se intentó, cuánto se ganó,
en qué plataforma, con qué estrategia, y si hubo error.

Uso:
    python scripts/profit_tracker.py --record --strategy A1 --profit 0.05 --status success
    python scripts/profit_tracker.py --report
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

LOGS_DIR = Path("logs")
RESULTS_DIR = Path("out")
LOGS_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

TRANSACTIONS_FILE = LOGS_DIR / "transactions.jsonl"
DAILY_SUMMARY_FILE = RESULTS_DIR / "daily_summary.json"
BYBIT_CATEGORY = "bybit_demo"
KNOWN_CATEGORIES = ("A", "B", "C", "D", "E", BYBIT_CATEGORY, "manual")


def record_attempt(
    strategy_id: str,
    category: str,
    asset: str,
    attempted_profit_usd: float,
    actual_profit_usd: float | None,
    status: str,  # "scanned", "executed", "success", "failed", "skipped"
    platform: str,
    error: str | None = None,
    tx_id: str | None = None,
    notes: str | None = None,
):
    """Registra un intento de ganancia en el log de transacciones."""
    timestamp = datetime.now(timezone.utc).isoformat()
    record = {
        "timestamp": timestamp,
        "strategy_id": strategy_id,
        "category": category,
        "asset": asset,
        "attempted_profit_usd": attempted_profit_usd,
        "actual_profit_usd": actual_profit_usd,
        "status": status,
        "platform": platform,
        "error": error,
        "tx_id": tx_id,
        "notes": notes,
    }

    with open(TRANSACTIONS_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"[ProfitTracker] Registrado: {strategy_id} | {asset} | "
          f"Estado: {status} | Ganancia: {actual_profit_usd if actual_profit_usd is not None else 'N/A'} USD")
    return record


def load_all_records() -> list[dict]:
    """Carga todos los registros del log."""
    if not TRANSACTIONS_FILE.exists():
        return []
    records = []
    with open(TRANSACTIONS_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def generate_report(category_filter: str | None = None) -> dict:
    """Genera un reporte consolidado de transacciones, opcionalmente filtrado por categoría."""
    records = load_all_records()
    if category_filter:
        records = [r for r in records if r.get("category") == category_filter]

    total_attempted = sum(r.get("attempted_profit_usd", 0) or 0 for r in records)
    total_actual = sum(r.get("actual_profit_usd", 0) or 0 for r in records if r.get("actual_profit_usd") is not None)
    successes = [r for r in records if r.get("status") == "success"]
    failures = [r for r in records if r.get("status") in ("failed", "skipped")]

    by_category: dict[str, dict] = {}
    for r in records:
        cat = r.get("category", "unknown")
        if cat not in by_category:
            by_category[cat] = {"count": 0, "profit_usd": 0.0}
        by_category[cat]["count"] += 1
        if r.get("actual_profit_usd") is not None:
            by_category[cat]["profit_usd"] += r["actual_profit_usd"]

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "category_filter": category_filter,
        "total_attempts": len(records),
        "total_attempted_profit_usd": round(total_attempted, 4),
        "total_actual_profit_usd": round(total_actual, 4),
        "successful_executions": len(successes),
        "failed_or_skipped": len(failures),
        "success_rate_percent": round((len(successes) / len(records)) * 100, 2) if records else 0.0,
        "by_category": by_category,
        "first_cent_achieved": any(
            r.get("actual_profit_usd") is not None and r["actual_profit_usd"] >= 0.01
            for r in records
        ),
    }
    return report


def print_report(category_filter: str | None = None):
    """Imprime el reporte por consola, opcionalmente filtrado por categoría."""
    report = generate_report(category_filter=category_filter)
    print("=" * 60)
    print("REPORTE DE GANANCIAS — Profit Tracker")
    if category_filter:
        print(f"Filtro categoría: {category_filter}")
    print("=" * 60)
    print(f"Fecha: {report['generated_at']}")
    print(f"Total de intentos: {report['total_attempts']}")
    print(f"Ganancia tentativa total: {report['total_attempted_profit_usd']} USD")
    print(f"Ganancia real total: {report['total_actual_profit_usd']} USD")
    print(f"Ejecuciones exitosas: {report['successful_executions']}")
    print(f"Fallidas / omitidas: {report['failed_or_skipped']}")
    print(f"Tasa de éxito: {report['success_rate_percent']}%")
    print(f"¿Primer centavo alcanzado?: {'SÍ' if report['first_cent_achieved'] else 'NO'}")
    print("-" * 60)
    print("Por categoría:")
    for cat, data in report["by_category"].items():
        print(f"  {cat}: {data['count']} intentos, {data['profit_usd']} USD ganados")
    print("=" * 60)

    # Guardar reporte
    with open(DAILY_SUMMARY_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"[OK] Reporte guardado en {DAILY_SUMMARY_FILE}")


def main():
    parser = argparse.ArgumentParser(description="Registra y reporta intentos de ganancia.")
    parser.add_argument("--record", action="store_true", help="Registrar un nuevo intento")
    parser.add_argument("--strategy", type=str, default="manual", help="ID de estrategia")
    parser.add_argument("--category", type=str, default="manual", help="Categoría (A-E, bybit_demo, manual)")
    parser.add_argument("--asset", type=str, default="N/A", help="Activo o producto")
    parser.add_argument("--attempted-profit", type=float, default=0.0, help="Ganancia tentativa en USD")
    parser.add_argument("--actual-profit", type=float, default=None, help="Ganancia real en USD")
    parser.add_argument("--status", type=str, default="scanned", help="Estado del intento")
    parser.add_argument("--platform", type=str, default="manual", help="Plataforma o exchange")
    parser.add_argument("--error", type=str, default=None, help="Mensaje de error si falló")
    parser.add_argument("--tx-id", type=str, default=None, help="ID de transacción")
    parser.add_argument("--notes", type=str, default=None, help="Notas adicionales")
    parser.add_argument("--report", action="store_true", help="Generar reporte consolidado")
    parser.add_argument("--filter-category", type=str, default=None, help="Filtrar reporte por categoría (ej: bybit_demo)")
    args = parser.parse_args()

    if args.record:
        record_attempt(
            strategy_id=args.strategy,
            category=args.category,
            asset=args.asset,
            attempted_profit_usd=args.attempted_profit,
            actual_profit_usd=args.actual_profit,
            status=args.status,
            platform=args.platform,
            error=args.error,
            tx_id=args.tx_id,
            notes=args.notes,
        )

    if args.report or (not args.record and not args.report):
        print_report(category_filter=args.filter_category)


if __name__ == "__main__":
    main()