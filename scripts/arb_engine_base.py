"""
Motor base para estrategias de arbitraje y generación de ganancias.
Clase abstracta que se extiende por cada estrategia concreta (A1-A5, B1-B5, etc.).

Uso:
    from scripts.arb_engine_base import ArbStrategy, Opportunity, Result
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from pathlib import Path
import json

LOGS_DIR = Path("logs")
RESULTS_DIR = Path("out")
LOGS_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class Opportunity:
    """Oportunidad detectada con sus parámetros clave."""
    strategy_id: str
    category: str
    asset: str
    buy_price: float
    sell_price: float
    spread: float
    estimated_fees: float
    net_profit: float
    confidence: float  # 0.0 a 1.0
    timestamp: str
    raw_data: Optional[Dict[str, Any]] = None

    def is_viable(self, min_profit: float = 0.01) -> bool:
        """Retorna True si la ganancia neta supera el mínimo (default 1 centavo USD)."""
        return self.net_profit >= min_profit and self.confidence > 0.5

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Result:
    """Resultado de ejecución de una estrategia."""
    strategy_id: str
    opportunity: Opportunity
    executed: bool
    actual_profit: Optional[float]
    error: Optional[str]
    timestamp: str
    tx_id: Optional[str] = None  # ID de transacción en exchange/marketplace

    def to_dict(self) -> Dict[str, Any]:
        return {
            "strategy_id": self.strategy_id,
            "opportunity": self.opportunity.to_dict(),
            "executed": self.executed,
            "actual_profit": self.actual_profit,
            "error": self.error,
            "timestamp": self.timestamp,
            "tx_id": self.tx_id,
        }


class ArbStrategy(ABC):
    """Clase base para toda estrategia de arbitraje/generación de ganancias."""

    def __init__(self, strategy_id: str, category: str, min_profit_usd: float = 0.01):
        self.strategy_id = strategy_id
        self.category = category
        self.min_profit_usd = min_profit_usd
        self.history: list[Result] = []

    @abstractmethod
    def scan(self) -> list[Opportunity]:
        """Busca oportunidades en tiempo real. Debe ser implementado por cada estrategia."""
        pass

    @abstractmethod
    def execute(self, opportunity: Opportunity) -> Result:
        """Ejecuta la operación. Debe ser implementado por cada estrategia."""
        pass

    def run_cycle(self) -> list[Result]:
        """Ciclo completo: scanear -> filtrar viables -> ejecutar -> registrar."""
        results = []
        opportunities = self.scan()

        print(f"[{self.strategy_id}] Oportunidades encontradas: {len(opportunities)}")

        for opp in opportunities:
            if not opp.is_viable(min_profit=self.min_profit_usd):
                print(f"  [SKIP] {opp.asset} - no viable (ganancia {opp.net_profit} < mínimo {self.min_profit_usd})")
                continue

            print(f"  [EXEC] {opp.asset} - ganancia estimada: {opp.net_profit} USD")
            result = self.execute(opp)
            self.history.append(result)
            results.append(result)

            self._log_result(result)

        return results

    def _log_result(self, result: Result):
        """Guarda el resultado en el log de ejecuciones."""
        log_file = LOGS_DIR / "executions.jsonl"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(result.to_dict(), ensure_ascii=False) + "\n")

    def save_history(self, filename: str = "strategy_history.json"):
        """Guarda el historial completo de la estrategia."""
        hist_file = RESULTS_DIR / filename
        with open(hist_file, "w", encoding="utf-8") as f:
            json.dump([r.to_dict() for r in self.history], f, indent=2, ensure_ascii=False)
        print(f"[{self.strategy_id}] Historial guardado en {hist_file}")

    def get_total_profit(self) -> float:
        """Suma de ganancias reales ejecutadas."""
        total = 0.0
        for r in self.history:
            if r.executed and r.actual_profit is not None:
                total += r.actual_profit
        return total

    def get_success_rate(self) -> float:
        """Porcentaje de ejecuciones exitosas."""
        if not self.history:
            return 0.0
        successes = sum(1 for r in self.history if r.executed and r.error is None)
        return (successes / len(self.history)) * 100.0


if __name__ == "__main__":
    print("Motor base de arbitraje cargado. Importa ArbStrategy para crear estrategias concretas.")