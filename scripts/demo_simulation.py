"""
Demo Simulation — Simulación offline de estrategias de ganancia desde 1 centavo.

Permite probar la lógica de arbitraje y productos digitales con datos históricos
simulados SIN riesgo financiero real. Útil para validar antes de conectar APIs reales.

Uso:
    python scripts/demo_simulation.py --category A --cycles 10
    python scripts/demo_simulation.py --category B --cycles 5
"""

import argparse
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

# Asegurar que se puede importar desde scripts/
sys.path.insert(0, str(Path(__file__).resolve().parent))

from arb_engine_base import ArbStrategy, Opportunity, Result

RESULTS_DIR = Path("out")
LOGS_DIR = Path("logs")
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)


class SimulatedArbStrategy(ArbStrategy):
    """Estrategia simulada para testing offline sin dinero real."""

    def __init__(self, strategy_id: str, category: str, base_volatility: float = 0.02):
        super().__init__(strategy_id, category, min_profit_usd=0.01)
        self.base_volatility = base_volatility
        random.seed(42)  # Resultados reproducibles

    def scan(self) -> list[Opportunity]:
        """Genera oportunidades simuladas con spreads aleatorios."""
        opportunities = []
        n_opps = random.randint(1, 5)

        for i in range(n_opps):
            asset = random.choice(["BTC/USDT", "ETH/USDT", "SOL/USDT", "ADA/USDT"])
            buy_price = random.uniform(10, 70000)
            spread_pct = random.uniform(0.0001, 0.05)  # 0.01% a 5%
            spread = buy_price * spread_pct
            fees = buy_price * 0.001  # 0.1% fees estimados
            net_profit = spread - fees
            confidence = random.uniform(0.6, 0.95)

            opp = Opportunity(
                strategy_id=self.strategy_id,
                category=self.category,
                asset=asset,
                buy_price=round(buy_price, 2),
                sell_price=round(buy_price + spread, 2),
                spread=round(spread, 4),
                estimated_fees=round(fees, 4),
                net_profit=round(max(net_profit, 0), 4),
                confidence=round(confidence, 2),
                timestamp=datetime.now(timezone.utc).isoformat(),
                raw_data={"simulated": True, "cycle": i},
            )
            opportunities.append(opp)

        return opportunities

    def execute(self, opportunity: Opportunity) -> Result:
        """Simula la ejecución con probabilidad de éxito del 85%."""
        success = random.random() < 0.85
        slippage = random.uniform(-0.0005, 0.0005) * opportunity.buy_price

        if success:
            actual_profit = round(max(opportunity.net_profit - abs(slippage), 0.001), 4)
            error = None
            tx_id = f"SIM_{random.randint(100000, 999999)}"
        else:
            actual_profit = 0.0
            error = "Simulated execution failure: slippage exceeded threshold"
            tx_id = None

        return Result(
            strategy_id=self.strategy_id,
            opportunity=opportunity,
            executed=success,
            actual_profit=actual_profit if success else None,
            error=error,
            timestamp=datetime.now(timezone.utc).isoformat(),
            tx_id=tx_id,
        )


def run_simulation(category: str, cycles: int, strategy_id: str = "SIM_DEFAULT"):
    """Ejecuta la simulación por varios ciclos y muestra resultados."""
    strategy = SimulatedArbStrategy(strategy_id=strategy_id, category=category)

    print(f"[Demo Simulation] Categoría: {category} | Ciclos: {cycles}")
    print("=" * 60)

    all_results = []
    for cycle in range(1, cycles + 1):
        print(f"\n[Ciclo {cycle}/{cycles}]")
        results = strategy.run_cycle()
        all_results.extend(results)

        for r in results:
            if r.executed:
                print(f"  [OK] {r.opportunity.asset} | Ganancia real: {r.actual_profit} USD | TX: {r.tx_id}")
            else:
                print(f"  [FAIL] {r.opportunity.asset} | Error: {r.error}")

    # Resumen final
    total_profit = strategy.get_total_profit()
    success_rate = strategy.get_success_rate()

    print("\n" + "=" * 60)
    print("RESUMEN DE SIMULACIÓN")
    print("=" * 60)
    print(f"Estrategia: {strategy_id}")
    print(f"Categoría: {category}")
    print(f"Ciclos ejecutados: {cycles}")
    print(f"Intentos totales: {len(all_results)}")
    print(f"Ejecuciones exitosas: {sum(1 for r in all_results if r.executed)}")
    print(f"Ganancia total simulada: {total_profit} USD")
    print(f"Tasa de éxito: {success_rate}%")
    print(f"¿Primer centavo alcanzado?: {'SÍ' if total_profit >= 0.01 else 'NO (aún)'}")
    print("=" * 60)

    # Guardar historial
    strategy.save_history(filename=f"simulation_{category}_{strategy_id}.json")

    # Guardar reporte de simulación
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "category": category,
        "strategy_id": strategy_id,
        "cycles": cycles,
        "total_attempts": len(all_results),
        "successful_executions": sum(1 for r in all_results if r.executed),
        "total_profit_usd": round(total_profit, 4),
        "success_rate_percent": round(success_rate, 2),
        "first_cent_achieved": total_profit >= 0.01,
        "results": [r.to_dict() for r in all_results],
    }

    report_file = RESULTS_DIR / f"simulation_report_{category}_{strategy_id}.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\n[OK] Reporte de simulación guardado en: {report_file}")
    print("\n[AVISO] Esta es una simulación con datos aleatorios. Para ganancias reales,")
    print("       conecta APIs de exchanges/marketplaces y ejecuta con capital real.")


def main():
    parser = argparse.ArgumentParser(description="Simulación offline de estrategias de ganancia.")
    parser.add_argument("--category", type=str, default="A",
                        help="Categoría a simular (A-E, default: A)")
    parser.add_argument("--cycles", type=int, default=10,
                        help="Número de ciclos de simulación (default: 10)")
    parser.add_argument("--strategy-id", type=str, default="SIM_DEFAULT",
                        help="ID de la estrategia simulada")
    args = parser.parse_args()

    run_simulation(
        category=args.category,
        cycles=args.cycles,
        strategy_id=args.strategy_id,
    )


if __name__ == "__main__":
    main()