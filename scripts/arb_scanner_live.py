"""
ARB SCANNER LIVE - Arbitraje con datos REALES (APIs publicas, sin credenciales)
Binance + Coinbase + Kraken + CoinGecko. Fees reales incluidos.
"""
import argparse
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

LOGS_DIR = Path("logs")
LOGS_DIR.mkdir(parents=True, exist_ok=True)
SCAN_LOG = LOGS_DIR / "arb_scans_live.jsonl"

FEES = {"Binance": 0.001, "Coinbase": 0.006, "Kraken": 0.0026}

PAR_CONFIG = {
    "BTCUSDT": {"cg": "bitcoin", "cb": "BTC", "kr": "XBTUSD", "nombre": "BTC/USD"},
    "ETHUSDT": {"cg": "ethereum", "cb": "ETH", "kr": "ETHUSD", "nombre": "ETH/USD"},
    "SOLUSDT": {"cg": "solana", "cb": "SOL", "kr": "SOLUSD", "nombre": "SOL/USD"},
    "ADAUSDT": {"cg": "cardano", "cb": "ADA", "kr": "ADAUSD", "nombre": "ADA/USD"},
}


def fetch_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "ArbScanner/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"  [ERROR] {url}: {e}")
        return {}


def get_precios(symbol, cfg):
    precios = {}
    d = fetch_json(f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}")
    if "price" in d:
        precios["Binance"] = float(d["price"])
    d = fetch_json(f"https://api.coinbase.com/v2/prices/{cfg['cb']}-USD/spot")
    if "data" in d and "amount" in d["data"]:
        precios["Coinbase"] = float(d["data"]["amount"])
    d = fetch_json(f"https://api.kraken.com/0/public/Ticker?pair={cfg['kr']}")
    for p in d.get("result", {}).values():
        if p.get("c"):
            precios["Kraken"] = float(p["c"][0])
            break
    d = fetch_json(f"https://api.coingecko.com/api/v3/simple/price?ids={cfg['cg']}&vs_currencies=usd")
    if cfg["cg"] in d:
        precios["CoinGecko (ref)"] = float(d[cfg["cg"]]["usd"])
    return precios


def scan_pair(symbol):
    if symbol not in PAR_CONFIG:
        print(f"[ERROR] Par no configurado: {symbol}. Disponibles: {', '.join(PAR_CONFIG)}")
        return None
    cfg = PAR_CONFIG[symbol]
    print(f"\n{'='*60}\nESCANDO EN VIVO: {cfg['nombre']}\n{'='*60}")
    precios = get_precios(symbol, cfg)
    for k, v in precios.items():
        print(f"  {k:18s} ${v:,.2f}")

    exch = {k: v for k, v in precios.items() if k != "CoinGecko (ref)"}
    if len(exch) < 2:
        print("\n[AVISO] Menos de 2 exchanges respondieron. Reintentar.")
        return None

    lista = sorted(exch.items(), key=lambda x: x[1])
    (barato, pb), (caro, pc) = lista[0], lista[-1]
    spread = pc - pb
    spread_pct = spread / pb * 100
    fee_c = FEES.get(barato, 0.001)
    fee_v = FEES.get(caro, 0.001)
    fees_pct = (fee_c + fee_v) * 100
    fees_usd = pb * (fee_c + fee_v)
    neta_usd = spread - fees_usd
    neta_pct = spread_pct - fees_pct
    viable = neta_pct > 0
    realista = neta_pct >= 0.5

    print(f"\n  Mas barato: {barato} ${pb:,.2f} | Mas caro: {caro} ${pc:,.2f}")
    print(f"  Spread: ${spread:,.4f} ({spread_pct:.4f}%) | Fees: {fees_pct:.2f}%")
    print(f"  GANANCIA NETA: ${neta_usd:,.4f} ({neta_pct:.4f}%)")
    print(f"  Viable: {'SI' if viable else 'NO'} | Realista>=0.5%: {'SI' if realista else 'NO'}")
    print("  Por monto:")
    for m in (1.0, 10.0, 100.0, 1000.0):
        g = m * neta_pct / 100 if neta_pct > 0 else 0
        print(f"    ${m:>8,.2f} -> ${g:>8,.4f}")

    resultado = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "par": symbol, "nombre": cfg["nombre"], "precios": precios,
        "comprar_en": barato, "vender_en": caro,
        "spread_pct": round(spread_pct, 4),
        "ganancia_neta_pct": round(neta_pct, 4),
        "ganancia_neta_usd": round(neta_usd, 4),
        "viable": viable, "viable_realista": realista,
    }
    with open(SCAN_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(resultado, ensure_ascii=False) + "\n")
    return resultado


def main():
    ap = argparse.ArgumentParser(description="Arbitraje real en vivo (APIs gratuitas)")
    ap.add_argument("--par", default="BTCUSDT")
    ap.add_argument("--todos", action="store_true")
    ap.add_argument("--historial", action="store_true")
    a = ap.parse_args()

    if a.historial:
        if SCAN_LOG.exists():
            lineas = SCAN_LOG.read_text(encoding="utf-8").strip().splitlines()
            print(f"\nHistorial: {len(lineas)} escaneos")
            for ln in lineas[-5:]:
                r = json.loads(ln)
                print(f"  {r['timestamp'][:19]} | {r['nombre']} | spread {r['spread_pct']:.4f}% | neta {r['ganancia_neta_pct']:.4f}% | viable {r['viable']}")
        else:
            print("Sin historial aun.")
        return

    pares = list(PAR_CONFIG) if a.todos else [a.par]
    res = [r for r in (scan_pair(p) for p in pares) if r]
    if res:
        print(f"\n{'='*60}\nRESUMEN: {len(res)} pares escaneados")
        realistas = [r for r in res if r["viable_realista"]]
        viables = [r for r in res if r["viable"]]
        print(f"  Realistas (>=0.5% neto): {len(realistas)} | Viables (>0): {len(viables)}")
        for r in realistas:
            print(f"  -> {r['nombre']}: {r['comprar_en']} -> {r['vender_en']} | neta {r['ganancia_neta_pct']:.4f}%")
        if not viables:
            print("  Sin oportunidad ahora: spreads no cubren fees.")
    print(f"\n[OK] Log: {SCAN_LOG}")


if __name__ == "__main__":
    main()