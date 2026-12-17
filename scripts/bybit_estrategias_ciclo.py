#!/usr/bin/env python3
"""
bybit_estrategias_ciclo.py — Ejecuta 500 variantes de estrategias Bybit demo
cada ciclo, registra SOLO las viables (ganancia neta > 0), evita duplicados.

Modo demo/testnet únicamente. Cero riesgo financiero.
"""

import itertools
import json
import os
import sys
import time
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "out" / "bybit_demo"
OUT_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = OUT_DIR / "estrategias_viables.jsonl"
HASH_FILE = OUT_DIR / "hashes_registrados.txt"
RESUMEN_FILE = OUT_DIR / "resumen_ciclo.md"

def safe_print(text):
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "cp1252"
        print(text.encode(enc, errors="replace").decode(enc))

def cargar_hashes_registrados():
    """Carga hashes de estrategias ya registradas para evitar duplicados."""
    if HASH_FILE.exists():
        return set(HASH_FILE.read_text(encoding="utf-8").splitlines())
    return set()

def guardar_hash(h):
    """Guarda un hash de estrategia ya registrada."""
    with open(HASH_FILE, "a", encoding="utf-8") as f:
        f.write(h + "\n")

def calcular_hash_estrategia(v):
    """Genera hash único para detectar duplicados."""
    clave = f"{v['par']}|{v['timeframe']}|{v['tipo_orden']}|{v['fee_maker']}|{v['fee_taker']}|{v['monto']}|{v['slippage']}|{v['spread_simulado']}"
    return hashlib.sha256(clave.encode("utf-8")).hexdigest()

def calcular_ganancia_estrategia(precio_compra, precio_venta, monto, fee_compra, fee_venta, slippage=0.0005):
    cantidad = monto / precio_compra
    costo_compra = monto * (1 + fee_compra)
    ingreso_venta = cantidad * precio_venta * (1 - fee_venta)
    slippage_costo = monto * slippage
    ganancia_bruta = ingreso_venta - costo_compra - slippage_costo
    return {
        "ganancia_bruta": round(ganancia_bruta, 4),
        "ganancia_neta_pct": round((ganancia_bruta / monto) * 100, 4),
        "viable": ganancia_bruta > 0,
    }

def generar_variantes_estrategias():
    """Genera 500 variantes de estrategias."""
    variantes = []
    pares = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT", "XRPUSDT", "DOGEUSDT"]
    timeframes = ["1m", "5m", "15m", "1h", "4h", "1d"]
    tipos_orden = ["limit", "market"]
    fee_makers = [0.001, 0.00075, 0.0005, 0.00025]
    fee_takers = [0.001, 0.00075, 0.0005, 0.00025]
    montos = [10, 50, 100, 500, 1000, 5000]
    slippages = [0.0001, 0.0005, 0.001, 0.002]
    spreads_simulados = [0.0005, 0.001, 0.002, 0.005, 0.01, 0.02]

    contador = 0
    max_variantes = 500

    for par in pares:
        for tf in timeframes:
            for tipo in tipos_orden:
                for fee_m in fee_makers:
                    for fee_t in fee_takers:
                        for monto in montos:
                            for slippage in slippages:
                                for spread in spreads_simulados:
                                    if contador >= max_variantes:
                                        break
                                    contador += 1
                                    precio_base = 50000 if "BTC" in par else 3000 if "ETH" in par else 100
                                    precio_compra = precio_base * (1 + spread / 2)
                                    precio_venta = precio_base * (1 - spread / 2)
                                    resultado = calcular_ganancia_estrategia(
                                        precio_compra, precio_venta, monto, fee_m, fee_t, slippage
                                    )
                                    variantes.append({
                                        "id": contador,
                                        "par": par,
                                        "timeframe": tf,
                                        "tipo_orden": tipo,
                                        "fee_maker": fee_m,
                                        "fee_taker": fee_t,
                                        "monto": monto,
                                        "slippage": slippage,
                                        "spread_simulado": spread,
                                        "precio_compra": round(precio_compra, 4),
                                        "precio_venta": round(precio_venta, 4),
                                        "ganancia_bruta": resultado["ganancia_bruta"],
                                        "ganancia_neta_pct": resultado["ganancia_neta_pct"],
                                        "viable": resultado["viable"],
                                        "timestamp": time.time(),
                                    })
    return variantes

def ejecutar_ciclo():
    """Ejecuta un ciclo de 500 variantes y registra solo las nuevas viables."""
    safe_print("=" * 60)
    safe_print("BYBIT DEMO — CICLO DE ESTRATEGIAS (500 variantes)")
    safe_print("=" * 60)
    safe_print("Modo: demo/testnet — CERO riesgo financiero")
    safe_print("Solo se registran estrategias VIABLES (ganancia > 0)")
    safe_print("")

    hashes_previos = cargar_hashes_registrados()
    variantes = generar_variantes_estrategias()

    viables = [v for v in variantes if v["viable"]]
    nuevas_viables = []

    for v in viables:
        h = calcular_hash_estrategia(v)
        if h not in hashes_previos:
            nuevas_viables.append(v)
            guardar_hash(h)
            hashes_previos.add(h)

    safe_print(f"Total variantes generadas: {len(variantes)}")
    safe_print(f"Estrategias viables en este ciclo: {len(viables)}")
    safe_print(f"Estrategias NUEVAS viables (no duplicadas): {len(nuevas_viables)}")

    if nuevas_viables:
        mejor = max(nuevas_viables, key=lambda x: x["ganancia_neta_pct"])
        safe_print(f"\nMEJOR ESTRATEGIA NUEVA:")
        safe_print(f"  Par: {mejor['par']} | Timeframe: {mejor['timeframe']}")
        safe_print(f"  Tipo: {mejor['tipo_orden']} | Fee maker: {mejor['fee_maker']}")
        safe_print(f"  Fee taker: {mejor['fee_taker']} | Monto: ${mejor['monto']}")
        safe_print(f"  Slippage: {mejor['slippage']} | Spread: {mejor['spread_simulado']}")
        safe_print(f"  Ganancia: ${mejor['ganancia_bruta']} ({mejor['ganancia_neta_pct']}%)")

        # Registrar nuevas viables en JSONL
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            for v in nuevas_viables:
                f.write(json.dumps(v, ensure_ascii=False) + "\n")
    else:
        safe_print("\nNo hay estrategias nuevas viables en este ciclo.")

    # Resumen del ciclo
    total_registradas = 0
    if LOG_FILE.exists():
        total_registradas = sum(1 for _ in open(LOG_FILE, encoding="utf-8"))

    resumen = f"""# RESUMEN CICLO BYBIT DEMO
Fecha: {time.strftime('%Y-%m-%d %H:%M:%S')}
Modo: demo/testnet — Cero riesgo financiero

## Resultado del ciclo
- Total variantes: {len(variantes)}
- Estrategias viables: {len(viables)}
- Estrategias NUEVAS viables (sin duplicar): {len(nuevas_viables)}
- Total acumuladas registradas: {total_registradas}

## Conclusión
Solo se registran estrategias con ganancia neta positiva real.
Las que no dan ganancia se descartan sin registrar.
"""

    with open(RESUMEN_FILE, "w", encoding="utf-8") as f:
        f.write(resumen)

    safe_print(f"\nResultados guardados en: {LOG_FILE}")
    safe_print(f"Resumen guardado en: {RESUMEN_FILE}")
    safe_print("=" * 60)

    return len(nuevas_viables) > 0

if __name__ == "__main__":
    exito = ejecutar_ciclo()
    sys.exit(0)