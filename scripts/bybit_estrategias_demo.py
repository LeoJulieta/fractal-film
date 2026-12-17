#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
bybit_estrategias_demo.py — Especialista Bybit en modo DEMO/TESTNET (costo $0, cero riesgo).
Explora estrategias de principio a fin en la cuenta demo:
  - Lectura pública de precios y velas (sin claves)
  - Análisis de múltiples temporalidades con klines reales y fallback simulado
  - Arbitraje triangular de 3 y 4 patas (USDT->BTC->ETH->SOL->USDT)
  - Arbitraje spot entre pares
  - Par trading estadístico (ratio ETH/BTC con z-score)
  - Grid trading, DCA semanal y Staking/Earn simulados
  - Umbral de viabilidad (> 0.2% neto por defecto) para no inflar métricas
  - Gestión de cartera en testnet (con claves del usuario, dinero ficticio)

ADVERTENCIA: Todo es modo demo/testnet. No se usa dinero real.
"""
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
BYBIT_DIR = OUT / "bybit_demo"
BYBIT_DIR.mkdir(exist_ok=True, parents=True)

UMBRAL_VIABILIDAD_PCT = 0.2

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def es_oportunidad_viable(retorno_neto_pct: float, umbral_pct: float = UMBRAL_VIABILIDAD_PCT) -> bool:
    """Devuelve True solo si el retorno neto porcentual supera el umbral mínimo."""
    return retorno_neto_pct > umbral_pct


def registrar(estrategia, par, detalle, resultado="demo"):
    registro = {
        "ts": ahora(),
        "estrategia": estrategia,
        "par": par,
        "resultado": resultado,
        "detalle": detalle,
    }
    logfile = BYBIT_DIR / "estrategias_demo.jsonl"
    with open(logfile, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return registro


def _registrar_en_profit_tracker(strategy_id: str, asset: str, attempted_usd: float, actual_usd: float, notes: str):
    """Registra una oportunidad viable en profit_tracker bajo categoría bybit_demo."""
    try:
        from profit_tracker import record_attempt
        record_attempt(
            strategy_id=strategy_id,
            category="bybit_demo",
            asset=asset,
            attempted_profit_usd=round(attempted_usd, 4),
            actual_profit_usd=round(actual_usd, 4),
            status="scanned",
            platform="Bybit Testnet (Demo)",
            notes=notes,
        )
    except Exception:  # noqa: BLE001
        pass


def get_public_tickers(symbols=None):
    """Lee precios públicos de Bybit (sin claves, funciona siempre).
    Bybit v5 acepta un solo símbolo o ninguno. Si se pasan varios, obtiene todos y filtra."""
    params = {"category": "spot"}
    qs = urllib.parse.urlencode(params)
    url = f"https://api-testnet.bybit.com/v5/market/tickers?{qs}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "BybitDemo/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            datos = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        return {"retCode": -1, "retMsg": str(e), "result": {"list": []}}

    if datos.get("retCode") != 0:
        return datos

    if symbols:
        simbolos_buscar = {s.replace("/", "").replace("-", "").upper() for s in symbols}
        filtrada = [t for t in datos["result"]["list"] if t.get("symbol", "").upper() in simbolos_buscar]
        if filtrada:
            datos["result"]["list"] = filtrada

    return datos


def get_public_klines(symbol: str, interval: str = "15m", limit: int = 100) -> dict:
    """Obtiene velas históricas de Bybit testnet reutilizando bybit_adapter.fetch_klines."""
    try:
        from bybit_adapter import fetch_klines
        return fetch_klines(symbol=symbol, intervalo=interval, limite=limit, testnet=True)
    except Exception as e:  # noqa: BLE001
        return {"retCode": -1, "error": str(e), "klines": []}


def parse_price(ticker):
    try:
        return {
            "symbol": ticker.get("symbol"),
            "bid": float(ticker.get("bid1Price", 0)),
            "ask": float(ticker.get("ask1Price", 0)),
            "last": float(ticker.get("lastPrice", 0)),
            "volume24h": float(ticker.get("turnover24h", 0)),
            "change24h": float(ticker.get("price24hPcnt", 0)) * 100,
        }
    except Exception:  # noqa: BLE001
        return None


def _valid_quote(ticker: dict | None) -> bool:
    return bool(ticker and ticker.get("bid", 0) > 0 and ticker.get("ask", 0) > 0)


def estrategia_triangular_simulada(umbral_pct: float = UMBRAL_VIABILIDAD_PCT):
    """Simula arbitraje triangular USDT->BTC->ETH->USDT con umbral de viabilidad."""
    datos = get_public_tickers(["BTCUSDT", "ETHUSDT", "ETHBTC"])
    if datos.get("retCode") != 0:
        return {"resultado": "error", "detalle": f"Bybit API: {datos.get('retMsg')}"}

    tickers = {t["symbol"]: parse_price(t) for t in datos["result"]["list"]}
    btc_usdt = tickers.get("BTCUSDT")
    eth_usdt = tickers.get("ETHUSDT")
    eth_btc = tickers.get("ETHBTC")

    if not all([_valid_quote(btc_usdt), _valid_quote(eth_usdt), _valid_quote(eth_btc)]):
        return {"resultado": "error", "detalle": "Faltan datos válidos de algún par"}

    usdt_start = 1000.0
    btc_comprado = usdt_start / btc_usdt["ask"]
    eth_comprado = btc_comprado / eth_btc["ask"]
    usdt_final = eth_comprado * eth_usdt["bid"]

    ganancia_bruta = usdt_final - usdt_start
    retorno_pct = (ganancia_bruta / usdt_start) * 100

    fees_estimados = usdt_start * 0.003  # 0.1% x 3 patas
    ganancia_neta = ganancia_bruta - fees_estimados
    retorno_neto_pct = (ganancia_neta / usdt_start) * 100
    viable = es_oportunidad_viable(retorno_neto_pct, umbral_pct)

    resultado = {
        "resultado": "demo",
        "detalle": (
            f"Triangular 3 patas: USDT${usdt_start:.0f} -> BTC -> ETH -> USDT${usdt_final:.2f}. "
            f"Bruta: ${ganancia_bruta:.2f} ({retorno_pct:.3f}%). "
            f"Fees (0.3%): ${fees_estimados:.2f}. "
            f"Neta: ${ganancia_neta:.2f} ({retorno_neto_pct:.3f}%). "
            f"{'VIABLE' if viable else f'NO VIABLE (<= {umbral_pct}%)'}."
        ),
        "usdt_start": usdt_start,
        "usdt_final": round(usdt_final, 4),
        "ganancia_bruta": round(ganancia_bruta, 4),
        "ganancia_neta": round(ganancia_neta, 4),
        "retorno_neto_pct": round(retorno_neto_pct, 4),
        "umbral_viabilidad_pct": umbral_pct,
        "viable": viable,
        "registrada": viable,
        "precios": {
            "BTCUSDT": btc_usdt,
            "ETHUSDT": eth_usdt,
            "ETHBTC": eth_btc,
        },
    }
    if viable:
        registrar("triangular_simulada", "BTC/ETH/USDT", json.dumps(resultado, ensure_ascii=False))
    return resultado


def estrategia_triangular_4_patas(
    usdt_start: float = 1000.0,
    fee_por_pata: float = 0.001,
    umbral_pct: float = UMBRAL_VIABILIDAD_PCT,
):
    """Arbitraje triangular de 4 patas: USDT -> BTC -> ETH -> SOL -> USDT usando pares líquidos."""
    datos = get_public_tickers(["BTCUSDT", "ETHUSDT", "SOLUSDT", "ETHBTC", "SOLETH"])
    if datos.get("retCode") != 0:
        return {"resultado": "error", "detalle": f"Bybit API: {datos.get('retMsg')}"}

    tickers = {t["symbol"]: parse_price(t) for t in datos["result"]["list"]}
    btc_usdt = tickers.get("BTCUSDT")
    eth_usdt = tickers.get("ETHUSDT")
    sol_usdt = tickers.get("SOLUSDT")
    eth_btc = tickers.get("ETHBTC")
    sol_eth = tickers.get("SOLETH")

    if not all([_valid_quote(btc_usdt), _valid_quote(eth_usdt), _valid_quote(sol_usdt)]):
        return {"resultado": "error", "detalle": "Faltan pares líquidos base (BTCUSDT, ETHUSDT, SOLUSDT)"}

    # Pata 1: USDT -> BTC
    btc_qty = usdt_start / btc_usdt["ask"]

    # Pata 2: BTC -> ETH (ETHBTC si es líquido; si no, cruce líquido vía USDT)
    uso_cruce_eth = False
    if _valid_quote(eth_btc):
        eth_qty = btc_qty / eth_btc["ask"]
    else:
        uso_cruce_eth = True
        eth_qty = (btc_qty * btc_usdt["bid"]) / eth_usdt["ask"]

    # Pata 3: ETH -> SOL (SOLETH si es líquido; si no, cruce líquido vía USDT)
    uso_cruce_sol = False
    if _valid_quote(sol_eth):
        sol_qty = eth_qty / sol_eth["ask"]
    else:
        uso_cruce_sol = True
        sol_qty = (eth_qty * eth_usdt["bid"]) / sol_usdt["ask"]

    # Pata 4: SOL -> USDT
    usdt_final = sol_qty * sol_usdt["bid"]

    ganancia_bruta = usdt_final - usdt_start
    retorno_bruto_pct = (ganancia_bruta / usdt_start) * 100
    fees_estimados = usdt_start * (fee_por_pata * 4)
    ganancia_neta = ganancia_bruta - fees_estimados
    retorno_neto_pct = (ganancia_neta / usdt_start) * 100
    viable = es_oportunidad_viable(retorno_neto_pct, umbral_pct)

    resultado = {
        "resultado": "demo",
        "ruta": "USDT->BTC->ETH->SOL->USDT",
        "detalle": (
            f"Triangular 4 patas: USDT${usdt_start:.0f} -> BTC -> ETH -> SOL -> USDT${usdt_final:.2f}. "
            f"Bruta: ${ganancia_bruta:.2f} ({retorno_bruto_pct:.3f}%). "
            f"Fees (0.4%): ${fees_estimados:.2f}. "
            f"Neta: ${ganancia_neta:.2f} ({retorno_neto_pct:.3f}%). "
            f"{'VIABLE' if viable else f'NO VIABLE (<= {umbral_pct}%)'}."
        ),
        "usdt_start": usdt_start,
        "usdt_final": round(usdt_final, 4),
        "ganancia_bruta": round(ganancia_bruta, 4),
        "fees_estimados": round(fees_estimados, 4),
        "ganancia_neta": round(ganancia_neta, 4),
        "retorno_neto_pct": round(retorno_neto_pct, 4),
        "umbral_viabilidad_pct": umbral_pct,
        "viable": viable,
        "registrada": viable,
        "cruce_liquido": {"btc_eth": uso_cruce_eth, "eth_sol": uso_cruce_sol},
        "precios": {
            "BTCUSDT": btc_usdt,
            "ETHUSDT": eth_usdt,
            "SOLUSDT": sol_usdt,
        },
    }
    if viable:
        registrar("triangular_4_patas", "USDT/BTC/ETH/SOL", json.dumps(resultado, ensure_ascii=False))
    return resultado


def estrategia_arbitraje_spot_simulado(umbral_pct: float = UMBRAL_VIABILIDAD_PCT):
    """Compara precios entre pares para detectar oportunidades de arbitraje spot."""
    pares = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT", "XRPUSDT", "DOGEUSDT"]
    datos = get_public_tickers(pares)
    if datos.get("retCode") != 0:
        return {"resultado": "error", "detalle": f"Bybit API: {datos.get('retMsg')}"}

    precios = {}
    for t in datos["result"]["list"]:
        p = parse_price(t)
        if _valid_quote(p):
            precios[p["symbol"]] = p

    oportunidades = []
    fee_ida_vuelta_pct = 0.2
    for symbol, p in precios.items():
        spread_pct = ((p["ask"] - p["bid"]) / p["bid"]) * 100
        spread_neto_pct = spread_pct - fee_ida_vuelta_pct
        oportunidades.append({
            "symbol": symbol,
            "bid": p["bid"],
            "ask": p["ask"],
            "spread_pct": round(spread_pct, 4),
            "spread_neto_pct": round(spread_neto_pct, 4),
            "viable_arbitraje": es_oportunidad_viable(spread_neto_pct, umbral_pct),
        })

    oportunidades.sort(key=lambda x: x["spread_pct"], reverse=True)
    hay_viable = any(op["viable_arbitraje"] for op in oportunidades)

    resultado = {
        "resultado": "demo",
        "detalle": (
            f"Escaneados {len(oportunidades)} pares. Mejor spread: "
            f"{oportunidades[0]['symbol']} {oportunidades[0]['spread_pct']:.3f}% "
            f"({'VIABLE' if hay_viable else 'sin oportunidad viable'})"
            if oportunidades else "Sin datos"
        ),
        "oportunidades": oportunidades,
        "viable": hay_viable,
        "registrada": hay_viable,
        "umbral_viabilidad_pct": umbral_pct,
        "timestamp": ahora(),
    }
    if hay_viable:
        registrar("arbitraje_spot", "MULTI", json.dumps(resultado, ensure_ascii=False))
    return resultado


def _calcular_estadisticas(valores: list[float]) -> tuple[float, float]:
    n = len(valores)
    if n == 0:
        return 0.0, 0.0
    media = sum(valores) / n
    varianza = sum((x - media) ** 2 for x in valores) / n
    return media, math.sqrt(varianza)


def estrategia_par_trading(
    symbol_a: str = "ETHUSDT",
    symbol_b: str = "BTCUSDT",
    intervalo: str = "15m",
    limite: int = 60,
    z_umbral: float = 2.0,
    umbral_pct: float = UMBRAL_VIABILIDAD_PCT,
):
    """Par trading estadístico (ratio ETH/BTC con z-score) usando klines o fallback limpio."""
    ka = get_public_klines(symbol_a, interval=intervalo, limit=limite)
    kb = get_public_klines(symbol_b, interval=intervalo, limit=limite)

    ratios = []
    fuente = "klines_reales"
    if ka.get("retCode") == 0 and kb.get("retCode") == 0:
        list_a = ka.get("klines", [])
        list_b = kb.get("klines", [])
        n = min(len(list_a), len(list_b))
        if n >= 5:
            for ca, cb in zip(list_a[-n:], list_b[-n:]):
                if cb["close"] > 0:
                    ratios.append(ca["close"] / cb["close"])

    if len(ratios) < 5:
        fuente = "fallback_simulado"
        base_ratio = 0.05
        tk = get_public_tickers([symbol_a, symbol_b])
        if tk.get("retCode") == 0:
            parsed = {t["symbol"]: parse_price(t) for t in tk.get("result", {}).get("list", [])}
            pa = parsed.get(symbol_a)
            pb = parsed.get(symbol_b)
            if pa and pb and pb["last"] > 0:
                base_ratio = pa["last"] / pb["last"]
        ratios = [base_ratio * (1 + 0.002 * math.sin(i * 0.5)) for i in range(20)]

    media, std = _calcular_estadisticas(ratios)
    ratio_actual = ratios[-1]
    z_score = (ratio_actual - media) / std if std > 0 else 0.0

    if z_score >= z_umbral:
        senal = "SHORT_ETH_LONG_BTC"
    elif z_score <= -z_umbral:
        senal = "LONG_ETH_SHORT_BTC"
    else:
        senal = "NEUTRAL"

    desvio_pct = abs((ratio_actual - media) / media) * 100 if media > 0 else 0.0
    retorno_estimado_neto_pct = max(0.0, desvio_pct - 0.2) if senal != "NEUTRAL" else 0.0
    viable = (senal != "NEUTRAL") and es_oportunidad_viable(retorno_estimado_neto_pct, umbral_pct)

    resultado = {
        "resultado": "demo",
        "fuente": fuente,
        "par": f"{symbol_a}/{symbol_b}",
        "intervalo": intervalo,
        "muestras": len(ratios),
        "ratio_actual": round(ratio_actual, 6),
        "ratio_media": round(media, 6),
        "ratio_std": round(std, 6),
        "z_score": round(z_score, 4),
        "z_umbral": z_umbral,
        "senal": senal,
        "retorno_estimado_neto_pct": round(retorno_estimado_neto_pct, 4),
        "umbral_viabilidad_pct": umbral_pct,
        "viable": viable,
        "registrada": viable,
        "detalle": (
            f"Par trading ETH/BTC ({fuente}): ratio={ratio_actual:.5f}, "
            f"media={media:.5f}, z={z_score:.2f}, señal={senal}."
        ),
    }
    if viable:
        registrar("par_trading", f"{symbol_a}/{symbol_b}", json.dumps(resultado, ensure_ascii=False))
    return resultado


def estrategia_grid(
    symbol: str = "BTCUSDT",
    capital_usdt: float = 1000.0,
    niveles: int = 5,
    rango_pct: float = 0.04,
    intervalo: str = "15m",
    limite: int = 50,
    umbral_pct: float = UMBRAL_VIABILIDAD_PCT,
):
    """Simulación Grid Trading en rango sobre datos reales de klines (con fallback limpio)."""
    if niveles < 2:
        niveles = 2

    kres = get_public_klines(symbol, interval=intervalo, limit=limite)
    precios = [k["close"] for k in kres.get("klines", []) if k.get("close", 0) > 0]
    fuente = "klines_reales"

    if len(precios) < 5:
        fuente = "fallback_simulado"
        precio_base = 60000.0
        tk = get_public_tickers([symbol])
        if tk.get("retCode") == 0 and tk.get("result", {}).get("list"):
            p = parse_price(tk["result"]["list"][0])
            if p and p["last"] > 0:
                precio_base = p["last"]
        precios = [
            precio_base * (1 + (rango_pct * 0.6) * math.sin(i * 0.7))
            for i in range(24)
        ]

    precio_ref = precios[0]
    precio_min = precio_ref * (1.0 - rango_pct)
    precio_max = precio_ref * (1.0 + rango_pct)
    paso = (precio_max - precio_min) / (niveles - 1)
    niveles_precio = [round(precio_min + i * paso, 4) for i in range(niveles)]

    capital_por_nivel = capital_usdt / niveles
    fee_por_lado = 0.001
    posiciones_abiertas = [False] * (niveles - 1)
    ciclos_cerrados = 0
    ganancia_bruta = 0.0
    fees_totales = 0.0

    for precio in precios:
        for i in range(niveles - 1):
            nivel_compra = niveles_precio[i]
            nivel_venta = niveles_precio[i + 1]
            if not posiciones_abiertas[i] and precio <= nivel_compra:
                posiciones_abiertas[i] = True
            elif posiciones_abiertas[i] and precio >= nivel_venta:
                posiciones_abiertas[i] = False
                ciclos_cerrados += 1
                spread_rel = (nivel_venta - nivel_compra) / nivel_compra
                ganancia_ciclo = capital_por_nivel * spread_rel
                fee_ciclo = capital_por_nivel * (fee_por_lado * 2)
                ganancia_bruta += ganancia_ciclo
                fees_totales += fee_ciclo

    ganancia_neta = ganancia_bruta - fees_totales
    retorno_neto_pct = (ganancia_neta / capital_usdt) * 100 if capital_usdt > 0 else 0.0
    viable = es_oportunidad_viable(retorno_neto_pct, umbral_pct)

    resultado = {
        "resultado": "demo",
        "fuente": fuente,
        "symbol": symbol,
        "capital_usdt": capital_usdt,
        "niveles": niveles,
        "rango": {"min": round(precio_min, 4), "max": round(precio_max, 4)},
        "niveles_precio": niveles_precio,
        "ciclos_cerrados": ciclos_cerrados,
        "ganancia_bruta": round(ganancia_bruta, 4),
        "fees_totales": round(fees_totales, 4),
        "ganancia_neta": round(ganancia_neta, 4),
        "retorno_neto_pct": round(retorno_neto_pct, 4),
        "umbral_viabilidad_pct": umbral_pct,
        "viable": viable,
        "registrada": viable,
        "detalle": (
            f"Grid {symbol} ({fuente}): {niveles} niveles [{precio_min:.2f}-{precio_max:.2f}], "
            f"{ciclos_cerrados} ciclos cerrados, neta ${ganancia_neta:.2f} ({retorno_neto_pct:.3f}%)."
        ),
    }
    if viable:
        registrar("grid_simulado", symbol, json.dumps(resultado, ensure_ascii=False))
    return resultado


def estrategia_dca(
    symbol: str = "BTCUSDT",
    monto_semanal_usdt: float = 10.0,
    semanas: int = 12,
    intervalo: str = "1d",
    umbral_pct: float = UMBRAL_VIABILIDAD_PCT,
    registrar_tracker: bool = True,
):
    """Simulación de compra semanal fija (DCA) con registro condicional en profit_tracker."""
    if semanas < 1:
        semanas = 1

    kres = get_public_klines(symbol, interval=intervalo, limit=min(1000, semanas * 7))
    klines = kres.get("klines", [])
    fuente = "klines_reales"

    precios_semanales = []
    if len(klines) >= semanas:
        paso = max(1, len(klines) // semanas)
        precios_semanales = [klines[i]["close"] for i in range(0, len(klines), paso)][:semanas]

    if len(precios_semanales) < semanas:
        fuente = "fallback_simulado"
        precio_base = 60000.0
        tk = get_public_tickers([symbol])
        if tk.get("retCode") == 0 and tk.get("result", {}).get("list"):
            p = parse_price(tk["result"]["list"][0])
            if p and p["last"] > 0:
                precio_base = p["last"]
        precios_semanales = [
            precio_base * (0.97 + 0.005 * i) for i in range(semanas)
        ]

    fee_rate = 0.001
    unidades_acumuladas = 0.0
    total_invertido = 0.0
    fees_totales = 0.0

    for px in precios_semanales:
        if px <= 0:
            continue
        fee = monto_semanal_usdt * fee_rate
        monto_neto = monto_semanal_usdt - fee
        unidades_acumuladas += monto_neto / px
        total_invertido += monto_semanal_usdt
        fees_totales += fee

    precio_actual = precios_semanales[-1]
    valor_actual = unidades_acumuladas * precio_actual
    ganancia_neta = valor_actual - total_invertido
    retorno_neto_pct = (ganancia_neta / total_invertido) * 100 if total_invertido > 0 else 0.0
    precio_promedio = total_invertido / unidades_acumuladas if unidades_acumuladas > 0 else 0.0
    viable = es_oportunidad_viable(retorno_neto_pct, umbral_pct)

    resultado = {
        "resultado": "demo",
        "fuente": fuente,
        "symbol": symbol,
        "semanas": len(precios_semanales),
        "monto_semanal_usdt": monto_semanal_usdt,
        "total_invertido_usdt": round(total_invertido, 4),
        "unidades_acumuladas": round(unidades_acumuladas, 8),
        "precio_promedio_compra": round(precio_promedio, 4),
        "precio_actual": round(precio_actual, 4),
        "valor_actual_usdt": round(valor_actual, 4),
        "fees_totales": round(fees_totales, 4),
        "ganancia_neta": round(ganancia_neta, 4),
        "retorno_neto_pct": round(retorno_neto_pct, 4),
        "umbral_viabilidad_pct": umbral_pct,
        "viable": viable,
        "registrada": viable,
        "detalle": (
            f"DCA {symbol} ({fuente}): {len(precios_semanales)} semanas x ${monto_semanal_usdt:.2f} "
            f"= ${total_invertido:.2f} invertidos, valor ${valor_actual:.2f}, "
            f"neta ${ganancia_neta:.2f} ({retorno_neto_pct:.3f}%)."
        ),
    }
    if viable:
        registrar("dca_semanal", symbol, json.dumps(resultado, ensure_ascii=False))
        if registrar_tracker:
            _registrar_en_profit_tracker(
                strategy_id="bybit_dca_demo",
                asset=symbol,
                attempted_usd=max(0.0, ganancia_neta),
                actual_usd=ganancia_neta,
                notes=resultado["detalle"],
            )
    return resultado


def estrategia_staking(
    moneda: str = "USDT",
    capital: float = 1000.0,
    apy_pct: float = 5.0,
    dias: int = 30,
    umbral_pct: float = UMBRAL_VIABILIDAD_PCT,
):
    """Cálculo de recompensas simuladas por Staking / Earn según APY y plazo."""
    tasa_anual = apy_pct / 100.0
    recompensa_simple = capital * tasa_anual * (dias / 365.0)
    tasa_diaria = (1.0 + tasa_anual) ** (1.0 / 365.0) - 1.0
    recompensa_compuesta = capital * (((1.0 + tasa_diaria) ** dias) - 1.0)
    retorno_neto_pct = (recompensa_compuesta / capital) * 100 if capital > 0 else 0.0
    viable = es_oportunidad_viable(retorno_neto_pct, umbral_pct)

    resultado = {
        "resultado": "demo",
        "moneda": moneda.upper(),
        "capital": capital,
        "apy_pct": apy_pct,
        "dias": dias,
        "recompensa_simple": round(recompensa_simple, 4),
        "recompensa_compuesta": round(recompensa_compuesta, 4),
        "capital_final_compuesto": round(capital + recompensa_compuesta, 4),
        "retorno_neto_pct": round(retorno_neto_pct, 4),
        "umbral_viabilidad_pct": umbral_pct,
        "viable": viable,
        "registrada": viable,
        "detalle": (
            f"Staking {moneda.upper()}: ${capital:.2f} al {apy_pct:.2f}% APY por {dias} días -> "
            f"recompensa compuesta ${recompensa_compuesta:.2f} ({retorno_neto_pct:.3f}%)."
        ),
    }
    if viable:
        registrar("staking_simulado", moneda.upper(), json.dumps(resultado, ensure_ascii=False))
    return resultado


def _clasificar_tendencia(klines: list[dict]) -> tuple[str, float, float]:
    closes = [k["close"] for k in klines]
    highs = [k["high"] for k in klines]
    lows = [k["low"] for k in klines]
    cambio_pct = ((closes[-1] - closes[0]) / closes[0]) * 100 if closes[0] > 0 else 0.0
    if cambio_pct > 0.5:
        tendencia = "alcista"
    elif cambio_pct > 0.1:
        tendencia = "alcista_leve"
    elif cambio_pct < -0.5:
        tendencia = "bajista"
    elif cambio_pct < -0.1:
        tendencia = "bajista_leve"
    else:
        tendencia = "lateral"
    return tendencia, min(lows), max(highs)


def estrategia_multi_temporalidad_simulada(symbol: str = "BTCUSDT"):
    """Análisis de múltiples temporalidades con klines reales (1m, 5m, 15m, 1h, 4h, 1d) y fallback simulado."""
    temporalidades = ["1m", "5m", "15m", "1h", "4h", "1d"]
    niveles = {}
    precio_actual = None
    tfs_reales = 0

    for tf in temporalidades:
        kres = get_public_klines(symbol, interval=tf, limit=50)
        klines = kres.get("klines", []) if kres.get("retCode") == 0 else []
        if len(klines) >= 2:
            tfs_reales += 1
            tendencia, soporte, resistencia = _clasificar_tendencia(klines)
            if precio_actual is None:
                precio_actual = klines[-1]["close"]
            niveles[tf] = {
                "tendencia": tendencia,
                "soporte": round(soporte, 4),
                "resistencia": round(resistencia, 4),
                "fuente": "klines_reales",
            }

    if tfs_reales == len(temporalidades) and precio_actual is not None:
        fuente = "klines_reales"
    else:
        # Fallback limpio para temporalidades faltantes o fallo completo de klines
        if precio_actual is None:
            datos = get_public_tickers([symbol])
            if datos.get("retCode") != 0 or not datos.get("result", {}).get("list"):
                return {"resultado": "error", "detalle": f"Bybit API: {datos.get('retMsg') or 'sin datos'}"}
            t = parse_price(datos["result"]["list"][0])
            if not t or t["last"] <= 0:
                return {"resultado": "error", "detalle": f"No se pudo parsear el precio de {symbol}"}
            precio_actual = t["last"]

        fuente = "mixto_con_fallback" if tfs_reales > 0 else "fallback_simulado"
        sim_offsets = {
            "1m": ("lateral", 0.005),
            "5m": ("alcista_leve", 0.01),
            "15m": ("alcista", 0.015),
            "1h": ("alcista_moderado", 0.02),
            "4h": ("neutral", 0.03),
            "1d": ("neutral", 0.05),
        }
        for tf in temporalidades:
            if tf not in niveles:
                tend, pct = sim_offsets[tf]
                niveles[tf] = {
                    "tendencia": tend,
                    "soporte": round(precio_actual * (1 - pct), 4),
                    "resistencia": round(precio_actual * (1 + pct), 4),
                    "fuente": "fallback_simulado",
                }

    alcistas = sum(1 for v in niveles.values() if "alcista" in v["tendencia"])
    bajistas = sum(1 for v in niveles.values() if "bajista" in v["tendencia"])
    if alcistas > bajistas:
        recomendacion = "Sesgo alcista multi-temporalidad; esperar confirmación en 15m/1h (demo)"
    elif bajistas > alcistas:
        recomendacion = "Sesgo bajista multi-temporalidad; priorizar cautela o cobertura (demo)"
    else:
        recomendacion = "Esperar confirmación en 15m/1h antes de entrada (demo)"

    resultado = {
        "resultado": "demo",
        "fuente": fuente,
        "detalle": (
            f"Multi-temporalidad {symbol} ({fuente}): precio actual ${precio_actual:.2f}. "
            f"Analizadas {len(niveles)} temporalidades."
        ),
        "precio_actual": precio_actual,
        "niveles": niveles,
        "recomendacion": recomendacion,
    }
    registrar("multi_temporalidad", symbol, json.dumps(resultado, ensure_ascii=False))
    return resultado


def estrategia_gestion_cartera_testnet(api_key, api_secret):
    """Consulta cartera en Bybit testnet (dinero ficticio, requiere claves)."""
    import hashlib
    import hmac

    if not api_key or not api_secret:
        return {
            "resultado": "sin_claves",
            "detalle": "Configura BYBIT_API_KEY y BYBIT_API_SECRET en .env para consultar cartera testnet.",
        }

    ts = int(time.time() * 1000)
    recv = 5000
    qs = "accountType=UNIFIED"
    sign = hmac.new(api_secret.encode(), f"{ts}{api_key}{recv}{qs}".encode(),
                    hashlib.sha256).hexdigest()
    url = f"https://api-testnet.bybit.com/v5/account/wallet-balance?{qs}"
    try:
        req = urllib.request.Request(url, headers={
            "X-BAPI-API-KEY": api_key,
            "X-BAPI-TIMESTAMP": str(ts),
            "X-BAPI-RECV-WINDOW": str(recv),
            "X-BAPI-SIGN": sign,
            "User-Agent": "BybitDemo/1.0",
        })
        with urllib.request.urlopen(req, timeout=15) as r:
            datos = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        return {"resultado": "error", "detalle": str(e)}

    if datos.get("retCode") != 0:
        return {"resultado": "error_api", "detalle": f"Bybit: {datos.get('retMsg')}"}

    saldos = []
    for c in datos["result"]["list"]:
        for eq in c.get("coins", []):
            bal = float(eq.get("walletBalance", 0))
            if bal > 0:
                saldos.append({
                    "moneda": eq.get("coin"),
                    "balance": bal,
                    "disponible": float(eq.get("availableToWithdraw", 0)),
                })

    resultado = {
        "resultado": "demo",
        "detalle": f"Cartera testnet consultada: {len(saldos)} monedas con saldo > 0 (dinero ficticio).",
        "saldos": saldos,
        "modo": "TESTNET",
    }
    registrar("gestion_cartera_testnet", "MULTI", json.dumps(resultado, ensure_ascii=False))
    return resultado


def ejecutar_todo(api_key="", api_secret=""):
    """Ejecuta todas las estrategias en secuencia (demo)."""
    print("=" * 60)
    print("BYBIT ESTRATEGIAS DEMO — MODO TESTNET (cero riesgo)")
    print("=" * 60)

    resultados = {}

    pasos = [
        ("arbitraje_spot", "Arbitraje spot simulado...", estrategia_arbitraje_spot_simulado),
        ("triangular", "Estrategia triangular 3 patas...", estrategia_triangular_simulada),
        ("triangular_4_patas", "Estrategia triangular 4 patas (USDT->BTC->ETH->SOL->USDT)...", estrategia_triangular_4_patas),
        ("par_trading", "Par trading estadístico (ETH/BTC z-score)...", estrategia_par_trading),
        ("grid", "Grid trading simulado...", estrategia_grid),
        ("dca", "DCA semanal simulado...", estrategia_dca),
        ("staking", "Staking / Earn APY simulado...", estrategia_staking),
        ("multi_temporalidad", "Análisis multi-temporalidad...", estrategia_multi_temporalidad_simulada),
        ("cartera_testnet", "Consulta cartera testnet...", lambda: estrategia_gestion_cartera_testnet(api_key, api_secret)),
    ]

    total = len(pasos)
    for idx, (clave, titulo, fn) in enumerate(pasos, start=1):
        print(f"\n[{idx}/{total}] {titulo}")
        res = fn()
        resultados[clave] = res
        print(f"    {res['detalle']}")

    print("\n" + "=" * 60)
    print("TODAS LAS ESTRATEGIAS SON MODO DEMO — SIN DINERO REAL")
    print("=" * 60)

    resumen = {
        "ts": ahora(),
        "modo": "TESTNET_DEMO",
        "resultados": resultados,
    }
    with open(BYBIT_DIR / "resumen_estrategias.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)

    return resumen


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    env = {}
    env_file = ROOT / ".env"
    if env_file.exists():
        for linea in env_file.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                k, v = linea.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")

    ejecutar_todo(env.get("BYBIT_API_KEY", ""), env.get("BYBIT_API_SECRET", ""))
