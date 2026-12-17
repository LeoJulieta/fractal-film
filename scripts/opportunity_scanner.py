"""
Opportunity Scanner — Escanea oportunidades de arbitraje y ganancia
desde 1 centavo en múltiples categorías y plataformas.

Uso:
    python scripts/opportunity_scanner.py --category A --limit 50

Categorías:
    A: Arbitraje Cripto (requiere API keys de exchanges)
    B: Productos Digitales (marketplaces)
    C: Micro-tareas y Testing
    D: Arbitraje de Info / Materias Primas
    E: Creación de Valor Cero Capital
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

LOGS_DIR = Path("logs")
RESULTS_DIR = Path("out")
LOGS_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def log_event(category: str, opportunity: dict, status: str = "scanned"):
    """Registra una oportunidad encontrada en la bitácora de resultados."""
    timestamp = datetime.now(timezone.utc).isoformat()
    record = {
        "timestamp": timestamp,
        "category": category,
        "opportunity": opportunity,
        "status": status,
    }
    log_file = LOGS_DIR / "opportunities.jsonl"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def scan_category_a(limit: int = 20):
    """
    Categoría A: Arbitraje Cripto.
    Escanea pares entre exchanges simulados. Requiere API keys reales para producción.
    """
    opportunities = []
    # Ejemplo de estructura (sin credenciales reales)
    mock_pairs = [
        {"pair": "BTC/USDT", "buy_exchange": "ExchangeA", "sell_exchange": "ExchangeB",
         "buy_price": 67000.0, "sell_price": 67015.0, "spread_usd": 15.0,
         "fees_estimate_usd": 2.0, "net_profit_usd": 13.0, "viable": True},
        {"pair": "ETH/USDT", "buy_exchange": "ExchangeC", "sell_exchange": "ExchangeA",
         "buy_price": 3450.0, "sell_price": 3452.50, "spread_usd": 2.50,
         "fees_estimate_usd": 1.0, "net_profit_usd": 1.50, "viable": True},
    ]
    for opp in mock_pairs[:limit]:
        log_event("A", opp, "scanned")
        opportunities.append(opp)
    return opportunities


def scan_category_b(limit: int = 20):
    """
    Categoría B: Productos Digitales.
    Detecta productos de alta demanda y bajo costo de creación.
    """
    opportunities = []
    mock_products = [
        {"product": "Prompt pack IA para marketing", "platform": "PromptBase",
         "creation_cost_usd": 0.0, "suggested_price_usd": 2.99,
         "platform_fee_usd": 0.60, "net_profit_usd": 2.39, "viable": True},
        {"product": "Plantilla Notion finanzas personales", "platform": "Gumroad",
         "creation_cost_usd": 0.0, "suggested_price_usd": 4.00,
         "platform_fee_usd": 0.50, "net_profit_usd": 3.50, "viable": True},
    ]
    for opp in mock_products[:limit]:
        log_event("B", opp, "scanned")
        opportunities.append(opp)
    return opportunities


def scan_category_c(limit: int = 20):
    """
    Categoría C: Micro-tareas y Testing.
    Lista tareas disponibles con pago inmediato desde centavos.
    """
    opportunities = []
    mock_tasks = [
        {"task": "Testeo de sitio web 15 min", "platform": "UserTesting",
         "pay_usd": 10.00, "approval_time_h": 7, "viable": True},
        {"task": "Encuesta de consumidor 5 min", "platform": "Clickworker",
         "pay_usd": 0.50, "approval_time_h": 24, "viable": True},
    ]
    for opp in mock_tasks[:limit]:
        log_event("C", opp, "scanned")
        opportunities.append(opp)
    return opportunities


def scan_category_d(limit: int = 20):
    """
    Categoría D: Arbitraje de Info / Materias Primas.
    Compara precios de commodities entre fuentes.
    """
    opportunities = []
    mock_commodities = [
        {"asset": "Oro (XAU/USD)", "source_a": 2650.00, "source_b": 2650.45,
         "spread_usd": 0.45, "viable": True},
        {"asset": "Petróleo Brent", "source_a": 78.20, "source_b": 78.35,
         "spread_usd": 0.15, "viable": True},
    ]
    for opp in mock_commodities[:limit]:
        log_event("D", opp, "scanned")
        opportunities.append(opp)
    return opportunities


def scan_category_e(limit: int = 20):
    """
    Categoría E: Creación de Valor Cero Capital.
    Servicios inmediatos sin inversión financiera.
    """
    opportunities = []
    mock_services = [
        {"service": "Configuración de prompts IA", "platform": "Fiverr",
         "price_usd": 5.00, "platform_fee_usd": 1.00, "net_profit_usd": 4.00,
         "viable": True},
        {"service": "Reducción de video para Reels/TikTok", "platform": "Upwork",
         "price_usd": 15.00, "platform_fee_usd": 3.00, "net_profit_usd": 12.00,
         "viable": True},
    ]
    for opp in mock_services[:limit]:
        log_event("E", opp, "scanned")
        opportunities.append(opp)
    return opportunities


SCANNERS = {
    "A": scan_category_a,
    "B": scan_category_b,
    "C": scan_category_c,
    "D": scan_category_d,
    "E": scan_category_e,
}


def main():
    parser = argparse.ArgumentParser(description="Escanea oportunidades de ganancia desde 1 centavo.")
    parser.add_argument("--category", choices=list(SCANNERS.keys()), default="A",
                        help="Categoría a escanear (default: A)")
    parser.add_argument("--limit", type=int, default=20,
                        help="Máximo de oportunidades a retornar (default: 20)")
    parser.add_argument("--all", action="store_true",
                        help="Escanear todas las categorías")
    args = parser.parse_args()

    print(f"[Opportunity Scanner] Iniciado {datetime.now(timezone.utc).isoformat()}")
    print(f"Categoría: {args.category if not args.all else 'TODAS'}")
    print(f"Límite por categoría: {args.limit}")
    print("-" * 60)

    all_opps = []
    categories = list(SCANNERS.keys()) if args.all else [args.category]

    for cat in categories:
        print(f"\n[+] Escaneando categoría {cat}...")
        opps = SCANNERS[cat](limit=args.limit)
        print(f"    Oportunidades encontradas: {len(opps)}")
        for opp in opps[:5]:
            print(f"    - {opp.get('pair', opp.get('product', opp.get('task', opp.get('asset', opp.get('service', 'N/A')))))} "
                  f"| Ganancia neta estimada: {opp.get('net_profit_usd', opp.get('pay_usd', 'N/A'))} USD")
        all_opps.extend(opps)

    # Guardar resumen
    summary_file = RESULTS_DIR / "scan_summary.json"
    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "categories": categories,
        "limit_per_category": args.limit,
        "total_opportunities": len(all_opps),
        "opportunities": all_opps,
    }
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print(f"[OK] Total oportunidades: {len(all_opps)}")
    print(f"[OK] Resumen guardado en: {summary_file}")
    print(f"[OK] Log detallado en: {LOGS_DIR / 'opportunities.jsonl'}")
    print("\n[AVISO] Estos son datos de ejemplo/estructura. Conecta tus APIs reales para producción.")


if __name__ == "__main__":
    main()