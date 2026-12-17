#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
arbitraje_p2p_rd.py — Directiva ChatGPT #49 "Analisis arbitraje P2P RD".

Sistema de deteccion de arbitraje:
  1) CICLOS TRIANGULARES reales por exchange: USDT -> X -> Y -> USDT con
     precios bid/ask REALES de APIs publicas (sin claves, costo $0):
       - Binance  https://api.binance.com/api/v3/ticker/24hr
       - OKX      https://www.okx.com/api/v5/market/tickers?instType=SPOT
       - Bybit    https://api.bybit.com/v5/market/tickers?category=spot
       - Bitget   https://api.bitget.com/api/v2/spot/market/tickers
  2) CROSS-EXCHANGE: mismo par comprado en el exchange mas barato y vendido
     en el mas caro (2 fees; transferencia entre exchanges NO modelada).
  3) PAPER TRADING: solo registra ciclos con neto > 0 (monto ficticio $100)
     en out/bybit_demo/p2p_rd_paper.jsonl con dedup por hash SHA-256 en
     out/bybit_demo/p2p_rd_hashes.txt.

Fees spot documentados (taker, por operacion): 0.10% en los 4 exchanges.
Un ciclo triangular = 3 operaciones = 0.30% de fees.
Fechas de precios: en vivo en el momento de ejecucion.

Modo demo/paper. Costo $0. NUNCA dinero real, sin claves, sin ordenes.
"""

import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "out" / "bybit_demo"
OUT_DIR.mkdir(parents=True, exist_ok=True)
PAPER_FILE = OUT_DIR / "p2p_rd_paper.jsonl"
HASH_FILE = OUT_DIR / "p2p_rd_hashes.txt"
INFORME_FILE = ROOT / "out" / "P2P_RD_INFORME.md"

FEES = {  # taker spot por operacion (documentado)
    "binance": 0.0010,
    "okx": 0.0010,
    "bybit": 0.0010,
    "bitget": 0.0010,
}
MONTO_FICTICIO = 100.0
ACTIVOS = ["BTC", "ETH", "SOL", "XRP", "ADA", "DOGE", "BNB"]
SPREAD_ESTIMADO = 0.0005  # 0.05% por lado cuando el exchange no da bid/ask
TIMEOUT_S = 15


def safe_print(text):
    """Imprime en consola cp1252 sin tronar con caracteres UTF-8."""
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "cp1252"
        print(text.encode(enc, errors="replace").decode(enc))


def http_json(url, intentos=3):
    """GET JSON con reintentos. Nunca lanza: devuelve None si todo falla."""
    ultimo_error = None
    for i in range(intentos):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0 (p2p-rd-paper)"}
            )
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            ultimo_error = f"HTTP {e.code}"
            if e.code == 429:
                time.sleep(2 * (i + 1))  # rate limit: espera y reintenta
            else:
                break
        except Exception as e:  # timeout, DNS, conexion
            ultimo_error = f"{type(e).__name__}: {e}"
            time.sleep(1)
    safe_print(f"    [ERROR red] {url[:70]} -> {ultimo_error}")
    return None


def _f(v):
    try:
        x = float(v)
        return x if x > 0 else None
    except (TypeError, ValueError):
        return None


# ----------------------------------------------------------------- FETCHERS
def fetch_binance():
    """ticker/24hr -> bidPrice/askPrice reales; fallback lastPrice."""
    j = http_json("https://api.binance.com/api/v3/ticker/24hr")
    out = {}
    if not isinstance(j, list):
        return out
    for t in j:
        sym = t.get("symbol", "")
        out[sym] = {
            "bid": _f(t.get("bidPrice")),
            "ask": _f(t.get("askPrice")),
            "last": _f(t.get("lastPrice")),
        }
    return out


def fetch_okx():
    """OKX SPOT tickers; bidPx/askPx pueden venir '0' -> fallback last."""
    j = http_json("https://www.okx.com/api/v5/market/tickers?instType=SPOT")
    out = {}
    if not isinstance(j, dict) or j.get("code") not in ("0", 0, None):
        return out
    for t in j.get("data", []):
        sym = t.get("instId", "").replace("-", "").upper()
        out[sym] = {
            "bid": _f(t.get("bidPx")),
            "ask": _f(t.get("askPx")),
            "last": _f(t.get("last")),
        }
    return out


def fetch_bybit():
    """Bybit v5 spot tickers; bid1Price/ask1Price."""
    j = http_json("https://api.bybit.com/v5/market/tickers?category=spot")
    out = {}
    if not isinstance(j, dict):
        return out
    res = (j.get("result") or {}).get("list") or []
    for t in res:
        sym = t.get("symbol", "")
        out[sym] = {
            "bid": _f(t.get("bid1Price")),
            "ask": _f(t.get("ask1Price")),
            "last": _f(t.get("lastPrice")),
        }
    return out


def fetch_bitget():
    """Bitget v2 spot tickers; bidPr/askPr."""
    j = http_json("https://www.bitget.com/api/v2/spot/market/tickers")
    out = {}
    if not isinstance(j, dict):
        return out
    for t in j.get("data", []) or []:
        sym = t.get("symbol", "")
        out[sym] = {
            "bid": _f(t.get("bidPr")),
            "ask": _f(t.get("askPr")),
            "last": _f(t.get("lastPr")),
        }
    return out


FETCHERS = {
    "binance": fetch_binance,
    "okx": fetch_okx,
    "bybit": fetch_bybit,
    "bitget": fetch_bitget,
}


def bid_ask(data, sym):
    """(bid, ask, fuente) o None. Fallback documentado: last +/- 0.05%."""
    d = data.get(sym)
    if not d:
        return None
    bid, ask, last = d.get("bid"), d.get("ask"), d.get("last")
    if bid and ask and bid > 0 and ask >= bid:
        return bid, ask, "bid/ask"
    if last and last > 0:
        return last * (1 - SPREAD_ESTIMADO), last * (1 + SPREAD_ESTIMADO), "last±0.05%"
    return None


# --------------------------------------------------------------- TRIANGULAR
def ciclos_triangulares(exchange, data, fee):
    """Enumerar USDT -> X -> Y -> USDT con pares reales disponibles."""
    resultados = []
    for x in ACTIVOS:
        for y in ACTIVOS:
            if x == y:
                continue
            s1 = f"{x}USDT"   # USDT -> X
            s2 = f"{y}{x}"    # X    -> Y (par Y/X, quote = X)
            s3 = f"{y}USDT"   # Y    -> USDT
            p1 = bid_ask(data, s1)
            p2 = bid_ask(data, s2)
            p3 = bid_ask(data, s3)
            if not (p1 and p2 and p3):
                continue
            ask1, fu1 = p1[1], p1[2]
            ask2, fu2 = p2[1], p2[2]
            bid3, fu3 = p3[0], p3[2]
            # por 1 USDT inicial: X = 1/ask1 ; Y = X/ask2 ; USDT_out = Y*bid3
            bruto = (1.0 / ask1) * (1.0 / ask2) * bid3
            neto = bruto * (1.0 - fee) ** 3 - 1.0
            resultados.append({
                "tipo": "triangular",
                "exchange": exchange,
                "ciclo": f"USDT->{x}->{y}->USDT",
                "pares": [s1, s2, s3],
                "bruto_pct": round((bruto - 1.0) * 100, 4),
                "neto_pct": round(neto * 100, 4),
                "fee_op": fee,
                "fee_total_pct": round(fee * 3 * 100, 4),
                "fuente_precios": f"{fu1}/{fu2}/{fu3}",
                "ganancia_usd_100": round(MONTO_FICTICIO * neto, 4),
            })
    return resultados


# ------------------------------------------------------------ CROSS-EXCHANGE
def cross_exchange(datas, fee):
    """Mismo par: comprar donde ask es menor, vender donde bid es mayor."""
    # indice: sym -> {exchange: (bid, ask, fuente)}
    idx = {}
    for ex, data in datas.items():
        for sym, d in data.items():
            ba = bid_ask(data, sym)
            if ba:
                idx.setdefault(sym, {})[ex] = ba
    res = []
    for sym, por_ex in idx.items():
        if len(por_ex) < 2:
            continue
        mejor_ask_ex = min(por_ex, key=lambda e: por_ex[e][1])
        mejor_bid_ex = max(por_ex, key=lambda e: por_ex[e][0])
        if mejor_ask_ex == mejor_bid_ex:
            continue
        ask = por_ex[mejor_ask_ex][1]
        bid = por_ex[mejor_bid_ex][0]
        bruto = bid / ask
        neto = bruto * (1.0 - fee) ** 2 - 1.0  # 2 fees (compra + venta)
        res.append({
            "tipo": "cross",
            "par": sym,
            "compra_en": mejor_ask_ex,
            "venda_en": mejor_bid_ex,
            "ask": round(ask, 8),
            "bid": round(bid, 8),
            "bruto_pct": round((bruto - 1.0) * 100, 4),
            "neto_pct": round(neto * 100, 4),
            "fee_total_pct": round(fee * 2 * 100, 4),
            "ganancia_usd_100": round(MONTO_FICTICIO * neto, 4),
            "nota": "transferencia entre exchanges no modelada",
        })
    res.sort(key=lambda r: r["neto_pct"], reverse=True)
    return res


# ------------------------------------------------------------ PAPER TRADING
def cargar_hashes():
    if HASH_FILE.exists():
        return set(HASH_FILE.read_text(encoding="utf-8").splitlines())
    return set()


def clave_hash(reg):
    if reg["tipo"] == "triangular":
        base = f"tri|{reg['exchange']}|{reg['ciclo']}"
    else:
        base = f"cross|{reg['par']}|{reg['compra_en']}|{reg['venda_en']}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()


def registrar_paper(oportunidades, hashes):
    """Solo neto > 0, con dedup. Devuelve (nuevas, total_positivas)."""
    positivas = [o for o in oportunidades if o["neto_pct"] > 0]
    nuevas = []
    for o in positivas:
        h = clave_hash(o)
        if h in hashes:
            continue
        hashes.add(h)
        nuevas.append(h)
        with open(HASH_FILE, "a", encoding="utf-8") as f:
            f.write(h + "\n")
        reg = dict(o)
        reg["monto_ficticio_usd"] = MONTO_FICTICIO
        reg["paper"] = True
        reg["dinero_real"] = False
        reg["ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(PAPER_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(reg, ensure_ascii=False) + "\n")
    return len(nuevas), len(positivas)


# ----------------------------------------------------------------- INFORME
def generar_informe(datas_ok, todos, cross, n_eval, n_pos, n_nuevas):
    top_tri = sorted([t for t in todos if t["tipo"] == "triangular"],
                     key=lambda r: r["neto_pct"], reverse=True)[:10]
    top_cross = cross[:10]
    fecha = time.strftime("%Y-%m-%d %H:%M:%S")
    lineas = []
    lineas.append("# INFORME ARBITRAJE P2P RD (directiva ChatGPT #49)")
    lineas.append("")
    lineas.append(f"**Generado:** {fecha} | **Costo:** $0 | **Modo:** paper/demo, APIs publicas sin claves.")
    lineas.append("**NUNCA dinero real. Sin ordenes, sin cuentas, sin git push.**")
    lineas.append("")
    lineas.append("## 1. Alcance y fuentes")
    lineas.append("")
    lineas.append("| Exchange | Endpoint | Fee taker/operacion | Estado |")
    lineas.append("|---|---|---|---|")
    urls = {
        "binance": "api.binance.com/api/v3/ticker/24hr",
        "okx": "www.okx.com/api/v5/market/tickers?instType=SPOT",
        "bybit": "api.bybit.com/v5/market/tickers?category=spot",
        "bitget": "www.bitget.com/api/v2/spot/market/tickers",
    }
    for ex in FEES:
        estado = f"OK ({len(datas_ok.get(ex, {}))} tickers)" if ex in datas_ok else "FALLO de red"
        lineas.append(f"| {ex.capitalize()} | `{urls[ex]}` | {FEES[ex]*100:.2f}% | {estado} |")
    lineas.append("")
    lineas.append("**Fees aplicadas:** 0.10% por operacion en los 4 exchanges.")
    lineas.append("Triangular = 3 operaciones = **0.30%** total. Cross-exchange = 2 operaciones = **0.20%**")
    lineas.append("(mas transferencia entre exchanges, NO modelada aqui).")
    lineas.append("")
    lineas.append("## 2. Top 10 ciclos triangulares (mayor neto, honestidad: pueden ser negativos)")
    lineas.append("")
    lineas.append("| # | Exchange | Ciclo | Bruto % | Neto % (tras 0.30% fees) | Ganancia c/ $100 | Fuente precios |")
    lineas.append("|---|---|---|---|---|---|---|")
    for i, t in enumerate(top_tri, 1):
        lineas.append(
            f"| {i} | {t['exchange']} | {t['ciclo']} | {t['bruto_pct']:+.4f}% | "
            f"**{t['neto_pct']:+.4f}%** | ${t['ganancia_usd_100']:+.4f} | {t['fuente_precios']} |"
        )
    if not top_tri:
        lineas.append("| - | - | sin ciclos evaluados (fallo de red en todos los exchanges) | - | - | - | - |")
    lineas.append("")
    lineas.append("## 3. Top cross-exchange (mismo par, comprar barato / vender caro)")
    lineas.append("")
    lineas.append("| # | Par | Compra en | Venta en | Bruto % | Neto % (tras 0.20% fees) | Nota |")
    lineas.append("|---|---|---|---|---|---|---|")
    for i, c in enumerate(top_cross, 1):
        lineas.append(
            f"| {i} | {c['par']} | {c['compra_en']} (ask {c['ask']}) | {c['venda_en']} (bid {c['bid']}) | "
            f"{c['bruto_pct']:+.4f}% | **{c['neto_pct']:+.4f}%** | {c['nota']} |"
        )
    if not top_cross:
        lineas.append("| - | - | sin pares comunes entre exchanges vivos | - | - | - | - |")
    lineas.append("")
    lineas.append("## 4. Por que (no) son rentables hoy")
    lineas.append("")
    mejor_tri = top_tri[0]["neto_pct"] if top_tri else None
    mejor_cross = top_cross[0]["neto_pct"] if top_cross else None
    lineas.append(f"- Ciclos triangulares evaluados: **{n_eval}**. Con neto > 0: **{n_pos}**. "
                  f"Nuevos registrados en paper: **{n_nuevas}**.")
    lineas.append(f"- Mejor ciclo triangular neto: **{mejor_tri if mejor_tri is not None else 'n/d'}%**.")
    lineas.append(f"- Mejor cross-exchange neto: **{mejor_cross if mejor_cross is not None else 'n/d'}%**.")
    lineas.append("- Un ciclo triangular necesita bruto > 0.30% para ser positivo; en mercados spot "
                  "liquidos los precios entre pares estan arbitrados hasta ~0.05-0.10%, muy lejos de 0.30%.")
    lineas.append("- El cross-exchange gana el spread bruto entre exchanges pero resta 0.20% de fees "
                  "y la transferencia/retiro (no modelada) lo vuelve casi siempre negativo.")
    lineas.append("- Si aparece neto > 0, el paper trading lo registra automaticamente con $100 ficticios "
                  "y dedup por hash (p2p_rd_paper.jsonl).")
    lineas.append("")
    lineas.append("## 5. Siguiente paso")
    lineas.append("")
    lineas.append("1. Repetir el escaneo en horarios de alta volatilidad (aperturas EU/US) cuando los "
                  "spreads se ensanchan: `python scripts\\arbitraje_p2p_rd.py`.")
    lineas.append("2. Si neto > 0 se mantiene en N corridas seguidas, ampliar a fees maker (0.10%/0.05%) "
                  "y pares con BNB/ETH como base para mas triangulos.")
    lineas.append("3. Cross-exchange: anadir estimacion de fee de retiro por exchange para decidir si "
                  "compensa mover fondos (siguiente iteracion, sigue en paper).")
    lineas.append("")
    lineas.append("<!-- generado por scripts/arbitraje_p2p_rd.py -->")
    INFORME_FILE.write_text("\n".join(lineas), encoding="utf-8")


# --------------------------------------------------------------------- MAIN
def main():
    safe_print("=" * 62)
    safe_print("P2P RD — ARBITRAJE TRIANGULAR + CROSS-EXCHANGE (directiva #49)")
    safe_print("=" * 62)
    safe_print("Modo paper/demo — costo $0 — APIs publicas, sin claves, sin ordenes.")

    datas_ok = {}
    for ex, fn in FETCHERS.items():
        safe_print(f"  Descargando {ex} ...")
        data = fn()
        if data:
            datas_ok[ex] = data
            safe_print(f"    OK: {len(data)} tickers")
        else:
            safe_print(f"    FALLO: {ex} sin datos (timeout/429/red) — se omite sin morir.")

    if not datas_ok:
        safe_print("[FATAL] Ningun exchange respondio. Se genera informe honesto vacio.")
        generar_informe({}, [], [], 0, 0, 0)
        safe_print(f"Informe: {INFORME_FILE}")
        return 2

    todos = []
    for ex, data in datas_ok.items():
        c = ciclos_triangulares(ex, data, FEES[ex])
        todos.extend(c)
        safe_print(f"  {ex}: {len(c)} ciclos triangulares evaluados")

    cross = cross_exchange(datas_ok, 0.0010)
    safe_print(f"  cross-exchange: {len(cross)} pares comparados entre exchanges")

    n_eval = len(todos) + len(cross)
    n_pos = sum(1 for t in todos if t["neto_pct"] > 0) + sum(1 for c in cross if c["neto_pct"] > 0)
    hashes = cargar_hashes()
    n_nuevas, _ = registrar_paper(todos + cross, hashes)

    # Top 5 en consola (honesto, con negativos)
    top = sorted(todos, key=lambda r: r["neto_pct"], reverse=True)[:5]
    safe_print("")
    safe_print("TOP 5 CICLOS TRIANGULARES (neto tras fees 0.30%):")
    for i, t in enumerate(top, 1):
        safe_print(f"  {i}. [{t['exchange']}] {t['ciclo']} -> neto {t['neto_pct']:+.4f}% (${t['ganancia_usd_100']:+.4f} c/ $100)")
    if cross:
        c = cross[0]
        safe_print(f"MEJOR CROSS: {c['par']} {c['compra_en']}->{c['venda_en']} neto {c['neto_pct']:+.4f}%")

    safe_print("")
    safe_print(f"Exchanges vivos: {len(datas_ok)}/{len(FETCHERS)} | ciclos evaluados: {n_eval} | "
               f"neto>0: {n_pos} | nuevos registrados paper: {n_nuevas}")
    if n_pos == 0:
        safe_print("RESULTADO HONESTO: 0 oportunidades con neto > 0 (no se creo p2p_rd_paper.jsonl nuevo).")

    generar_informe(datas_ok, todos, cross, n_eval, n_pos, n_nuevas)
    safe_print(f"Informe: {INFORME_FILE}")
    safe_print(f"Paper:   {PAPER_FILE} (solo si hubo neto>0)")
    safe_print("=" * 62)
    return 0


if __name__ == "__main__":
    sys.exit(main())
