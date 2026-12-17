"""
BYBIT ADAPTER - Integracion real con Bybit API v5
==================================================
- SIN claves: consulta de precios publicos y klines (funciona ahora)
- CON claves (.env): lectura de cartera y ordenes firmadas HMAC (testnet por defecto)
- SEGURIDAD: sin funciones de retiro. BYBIT_TESTNET=true por defecto.

Uso:
    python scripts/bybit_adapter.py --precio BTCUSDT
    python scripts/bybit_adapter.py --precio BTCUSDT,ETHUSDT,SOLUSDT
    python scripts/bybit_adapter.py --klines --symbol BTCUSDT --intervalo 15m --limite 100
    python scripts/bybit_adapter.py --cartera --moneda USDT
    python scripts/bybit_adapter.py --orden --symbol BTCUSDT --lado Buy --cantidad 0.001
    python scripts/bybit_adapter.py --orden --symbol BTCUSDT --lado Buy --cantidad 0.001 --tipo Limit --precio-limite 60000 --sl 58000 --tp 65000
    python scripts/bybit_adapter.py --stop-loss --symbol BTCUSDT --lado Sell --cantidad 0.001 --sl 58000
    python scripts/bybit_adapter.py --take-profit --symbol BTCUSDT --lado Sell --cantidad 0.001 --tp 65000
"""
import argparse
import hashlib
import hmac
import json
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent

BYBIT_INTERVAL_MAP = {
    "1m": "1",
    "3m": "3",
    "5m": "5",
    "15m": "15",
    "30m": "30",
    "1h": "60",
    "2h": "120",
    "4h": "240",
    "6h": "360",
    "12h": "720",
    "1d": "D",
    "d": "D",
    "1w": "W",
    "w": "W",
    "1M": "M",
    "M": "M",
}
VALID_BYBIT_INTERVALS = {"1", "3", "5", "15", "30", "60", "120", "240", "360", "720", "D", "W", "M"}


def load_env() -> dict:
    """Carga .env de la raiz del proyecto."""
    env = {}
    env_file = ROOT / ".env"
    if env_file.exists():
        for linea in env_file.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                k, v = linea.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def base_url(testnet: bool) -> str:
    return "https://api-testnet.bybit.com" if testnet else "https://api.bybit.com"


def map_interval_to_bybit(intervalo: str) -> str:
    """Mapea un intervalo legible (15m, 1h, 4h, 1d) al formato Bybit v5."""
    clean = intervalo.strip()
    if clean in VALID_BYBIT_INTERVALS:
        return clean
    if clean in BYBIT_INTERVAL_MAP:
        return BYBIT_INTERVAL_MAP[clean]
    lower = clean.lower()
    if lower in BYBIT_INTERVAL_MAP:
        return BYBIT_INTERVAL_MAP[lower]
    raise ValueError(f"Intervalo no soportado: {intervalo}. Usa ej: 1m, 5m, 15m, 1h, 4h, 1d, 1w")


def _is_retryable_exception(exc: Exception, retry_on_timeout: bool = True) -> bool:
    """Determina si una excepcion HTTP/red debe reintentarse (429 o timeout)."""
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code == 429
    if not retry_on_timeout:
        return False
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return True
    if isinstance(exc, urllib.error.URLError):
        reason = exc.reason
        if isinstance(reason, (TimeoutError, socket.timeout)):
            return True
        if "timed out" in str(reason).lower():
            return True
    return "timed out" in str(exc).lower()


def _request_with_retry(
    build_request: Callable[[], urllib.request.Request],
    timeout: int = 10,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    retry_on_timeout: bool = True,
) -> dict:
    """Ejecuta un Request con reintentos y backoff exponencial ante 429/timeout."""
    last_error = None
    for attempt in range(max_attempts):
        req = build_request()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            is_last = attempt >= max_attempts - 1
            if not is_last and _is_retryable_exception(exc, retry_on_timeout=retry_on_timeout):
                time.sleep(base_delay * (2 ** attempt))
                continue
            return {"error": str(last_error)}
    return {"error": str(last_error)}


def get_public(endpoint: str, params: dict, testnet: bool) -> dict:
    """GET publico a Bybit v5 con reintentos ante 429 y timeout."""
    qs = urllib.parse.urlencode(params)
    url = f"{base_url(testnet)}/v5{endpoint}" + (f"?{qs}" if qs else "")

    def build_req():
        return urllib.request.Request(url, headers={"User-Agent": "BybitAdapter/1.0"})

    return _request_with_retry(build_req, timeout=10, max_attempts=3, base_delay=0.5, retry_on_timeout=True)


def sign_request(secret: str, api_key: str, ts: int, recv: int, query: str) -> str:
    # Bybit v5 HMAC: timestamp + api_key + recv_window + query_or_body
    payload = f"{ts}{api_key}{recv}{query}"
    return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()


def get_private(endpoint: str, params: dict, api_key: str, api_secret: str, testnet: bool) -> dict:
    """GET firmado. SOLO lectura (cartera/orden). Sin retiros."""
    recv = 30000  # reloj local puede estar desfasado ~6.5s del servidor Bybit
    qs = urllib.parse.urlencode(sorted(params.items())) if params else ""
    url = f"{base_url(testnet)}/v5{endpoint}" + (f"?{qs}" if qs else "")

    def build_req():
        ts = int(time.time() * 1000)
        sign = sign_request(api_secret, api_key, ts, recv, qs)
        return urllib.request.Request(url, headers={
            "X-BAPI-API-KEY": api_key,
            "X-BAPI-TIMESTAMP": str(ts),
            "X-BAPI-RECV-WINDOW": str(recv),
            "X-BAPI-SIGN": sign,
            "User-Agent": "BybitAdapter/1.0",
        })

    return _request_with_retry(build_req, timeout=10, max_attempts=3, base_delay=0.5, retry_on_timeout=True)


def post_private(endpoint: str, params: dict, api_key: str, api_secret: str, testnet: bool) -> dict:
    """POST firmado para ordenes (sin retiros). Reintenta solo ante 429."""
    recv = 30000
    body_str = json.dumps(params)
    body_bytes = body_str.encode("utf-8")
    url = f"{base_url(testnet)}/v5{endpoint}"

    def build_req():
        ts = int(time.time() * 1000)
        sign = sign_request(api_secret, api_key, ts, recv, body_str)
        return urllib.request.Request(url, data=body_bytes, headers={
            "X-BAPI-API-KEY": api_key,
            "X-BAPI-TIMESTAMP": str(ts),
            "X-BAPI-RECV-WINDOW": str(recv),
            "X-BAPI-SIGN": sign,
            "Content-Type": "application/json",
            "User-Agent": "BybitAdapter/1.0",
        })

    return _request_with_retry(build_req, timeout=10, max_attempts=3, base_delay=0.5, retry_on_timeout=False)


def _emit_output(payload, as_json: bool, text_printer: Callable[[], None]):
    """Emite salida estructurada JSON o texto legible."""
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        text_printer()


def _parse_ticker_item(t: dict, testnet: bool) -> dict:
    return {
        "symbol": t.get("symbol", ""),
        "bid": float(t.get("bid1Price", 0) or 0),
        "ask": float(t.get("ask1Price", 0) or 0),
        "last": float(t.get("lastPrice", 0) or 0),
        "price24h_pct": round(float(t.get("price24hPcnt", 0) or 0) * 100, 4),
        "volume24h": float(t.get("turnover24h", 0) or 0),
        "testnet": testnet,
    }


def cmd_precio(symbol: str, testnet: bool, as_json: bool = False):
    """Consulta uno o multiples simbolos separados por coma en Bybit spot."""
    symbols = [s.strip().upper() for s in symbol.split(",") if s.strip()]
    if not symbols:
        symbols = ["BTCUSDT"]

    if len(symbols) == 1:
        d = get_public("/market/tickers", {"category": "spot", "symbol": symbols[0]}, testnet)
        if d.get("retCode") == 0 and d.get("result", {}).get("list"):
            item = _parse_ticker_item(d["result"]["list"][0], testnet)

            def _print_single():
                env_lbl = "testnet" if testnet else "mainnet"
                print(f"\nPRECIO EN VIVO {item['symbol']} (Bybit {env_lbl})")
                print(f"  Bid: ${item['bid']:,.4f} | Ask: ${item['ask']:,.4f}")
                print(f"  Ultimo: ${item['last']:,.4f} | 24h: {item['price24h_pct']:.2f}%")
                print(f"  Volumen 24h: {item['volume24h']:,.2f} USD")

            _emit_output(item, as_json, _print_single)
            return item

        err_payload = {"error": d, "testnet": testnet}
        _emit_output(err_payload, as_json, lambda: print(f"[ERROR] {d}"))
        return err_payload

    # Multiples simbolos: una llamada /market/tickers?category=spot y filtrado en orden
    d = get_public("/market/tickers", {"category": "spot"}, testnet)
    if d.get("retCode") == 0 and isinstance(d.get("result", {}).get("list"), list):
        by_sym = {
            t.get("symbol", "").upper(): _parse_ticker_item(t, testnet)
            for t in d["result"]["list"]
        }
        items = [by_sym[s] for s in symbols if s in by_sym]

        def _print_table():
            env_lbl = "testnet" if testnet else "mainnet"
            print(f"\nPRECIOS EN VIVO (Bybit {env_lbl})")
            if not items:
                print("  Sin coincidencias para los simbolos solicitados.")
                return
            print(f"{'Simbolo':<12} | {'Bid':>14} | {'Ask':>14} | {'Ultimo':>14} | {'24h %':>8} | {'Vol 24h (USD)':>16}")
            print("-" * 92)
            for it in items:
                print(
                    f"{it['symbol']:<12} | "
                    f"${it['bid']:>13,.4f} | "
                    f"${it['ask']:>13,.4f} | "
                    f"${it['last']:>13,.4f} | "
                    f"{it['price24h_pct']:>7.2f}% | "
                    f"{it['volume24h']:>16,.2f}"
                )

        _emit_output(items, as_json, _print_table)
        return items

    err_payload = {"error": d, "testnet": testnet}
    _emit_output(err_payload, as_json, lambda: print(f"[ERROR] {d}"))
    return err_payload


def fetch_klines(symbol: str, intervalo: str = "15m", limite: int = 100, testnet: bool = True) -> dict:
    """Obtiene y normaliza velas historicas desde /v5/market/kline (ordenadas cronologicamente)."""
    try:
        bybit_interval = map_interval_to_bybit(intervalo)
    except ValueError as exc:
        return {"retCode": -1, "error": str(exc), "klines": []}

    lim = max(1, min(int(limite), 1000))
    d = get_public(
        "/market/kline",
        {"category": "spot", "symbol": symbol.upper(), "interval": bybit_interval, "limit": lim},
        testnet,
    )
    if d.get("retCode") != 0:
        return {"retCode": d.get("retCode", -1), "error": d.get("retMsg", d.get("error", d)), "klines": []}

    raw_list = d.get("result", {}).get("list", [])
    klines = []
    for row in raw_list:
        if len(row) < 6:
            continue
        ts_ms = int(row[0])
        klines.append({
            "timestamp": ts_ms,
            "datetime": datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "volume": float(row[5]),
            "turnover": float(row[6]) if len(row) > 6 else 0.0,
        })
    klines.sort(key=lambda c: c["timestamp"])
    return {
        "retCode": 0,
        "symbol": symbol.upper(),
        "interval": intervalo,
        "bybit_interval": bybit_interval,
        "testnet": testnet,
        "count": len(klines),
        "klines": klines,
    }


def cmd_klines(symbol: str, intervalo: str = "15m", limite: int = 100, testnet: bool = True, as_json: bool = False):
    """Muestra velas historicas de Bybit v5."""
    res = fetch_klines(symbol=symbol, intervalo=intervalo, limite=limite, testnet=testnet)
    if res.get("retCode") == 0:
        def _print_klines():
            env_lbl = "testnet" if testnet else "mainnet"
            klines = res["klines"]
            print(f"\nKLINES {res['symbol']} ({res['interval']} -> {res['bybit_interval']}, {len(klines)} velas, Bybit {env_lbl})")
            if not klines:
                print("  Sin velas devueltas.")
                return
            muestra = klines[-20:]
            print(f"{'Fecha (UTC)':<19} | {'Open':>12} | {'High':>12} | {'Low':>12} | {'Close':>12} | {'Vol':>12}")
            print("-" * 92)
            for k in muestra:
                print(
                    f"{k['datetime']:<19} | "
                    f"{k['open']:>12,.4f} | "
                    f"{k['high']:>12,.4f} | "
                    f"{k['low']:>12,.4f} | "
                    f"{k['close']:>12,.4f} | "
                    f"{k['volume']:>12,.4f}"
                )

        _emit_output(res, as_json, _print_klines)
        return res

    _emit_output(res, as_json, lambda: print(f"[ERROR] {res.get('error')}"))
    return res


def cmd_cartera(testnet: bool, env: dict, moneda: str | None = None, as_json: bool = False):
    """Consulta saldos de la cartera UNIFIED, con filtro opcional por moneda."""
    key, sec = env.get("BYBIT_API_KEY", ""), env.get("BYBIT_API_SECRET", "")
    if not key or not sec:
        msg = {
            "error": "Sin claves en .env (BYBIT_API_KEY / BYBIT_API_SECRET)",
            "testnet": testnet,
        }

        def _print_nokeys():
            print("[AVISO] Sin claves en .env (BYBIT_API_KEY / BYBIT_API_SECRET).")
            print("        Consulta de precios publica disponible sin claves.")

        _emit_output(msg, as_json, _print_nokeys)
        return msg

    d = get_private("/account/wallet-balance", {"accountType": "UNIFIED"}, key, sec, testnet)
    if d.get("retCode") == 0:
        moneda_filter = moneda.strip().upper() if moneda else None
        coins = []
        for c in d.get("result", {}).get("list", []):
            for eq in c.get("coins", []):
                coin_name = str(eq.get("coin", "")).upper()
                bal = float(eq.get("walletBalance", 0) or 0)
                avail = float(eq.get("availableToWithdraw", 0) or 0)
                locked_raw = eq.get("locked")
                locked = float(locked_raw) if locked_raw not in (None, "") else max(0.0, round(bal - avail, 8))
                if moneda_filter:
                    if coin_name == moneda_filter:
                        coins.append({
                            "coin": coin_name,
                            "walletBalance": bal,
                            "availableToWithdraw": avail,
                            "locked": locked,
                        })
                elif bal > 0:
                    coins.append({
                        "coin": coin_name,
                        "walletBalance": bal,
                        "availableToWithdraw": avail,
                        "locked": locked,
                    })

        payload = {"testnet": testnet, "moneda": moneda_filter, "coins": coins}

        def _print_wallet():
            env_lbl = "testnet" if testnet else "mainnet"
            titulo = f"CARTERA ({env_lbl})" + (f" - Moneda: {moneda_filter}" if moneda_filter else "")
            print(f"\n{titulo}")
            if not coins:
                print("  Sin saldos coincidentes.")
                return
            for item in coins:
                print(
                    f"  {item['coin']}: balance={item['walletBalance']:,.6f} | "
                    f"disponible={item['availableToWithdraw']:,.6f} | "
                    f"bloqueado={item['locked']:,.6f}"
                )

        _emit_output(payload, as_json, _print_wallet)
        return payload

    err_payload = {"error": d, "testnet": testnet}
    _emit_output(err_payload, as_json, lambda: print(f"[ERROR] {d}"))
    return err_payload


def _normalize_order_type(tipo: str) -> str:
    clean = tipo.strip().lower()
    if clean == "market":
        return "Market"
    if clean in ("limit", "ordenlimite"):
        return "Limit"
    raise ValueError(f"Tipo de orden no soportado: {tipo}. Usa Market o Limit.")


def _confirm_mainnet_or_abort(testnet: bool, as_json: bool) -> bool:
    if testnet:
        return True
    if not as_json:
        print("[ADVERTENCIA] BYBIT_TESTNET=false -> ordenes con DINERO REAL.")
    conf = input("Escribe CONFIRMAR para continuar: ").strip()
    if conf != "CONFIRMAR":
        if as_json:
            print(json.dumps({"cancelled": True, "reason": "Confirmacion mainnet rechazada"}, ensure_ascii=False))
        else:
            print("Orden cancelada.")
        return False
    return True


def cmd_orden(
    symbol: str,
    lado: str,
    cantidad: str,
    testnet: bool,
    env: dict,
    tipo: str = "Market",
    precio_limite: str | None = None,
    sl: str | None = None,
    tp: str | None = None,
    as_json: bool = False,
):
    """Envia orden Market o Limit con SL/TP opcionales en Bybit v5 (testnet por defecto)."""
    key, sec = env.get("BYBIT_API_KEY", ""), env.get("BYBIT_API_SECRET", "")
    if not key or not sec:
        msg = {"error": "Sin claves en .env (BYBIT_API_KEY / BYBIT_API_SECRET)", "testnet": testnet}
        _emit_output(msg, as_json, lambda: print("[AVISO] Sin claves. Configura BYBIT_API_KEY y BYBIT_API_SECRET en .env"))
        return msg

    try:
        order_type = _normalize_order_type(tipo)
    except ValueError as exc:
        err = {"error": str(exc), "testnet": testnet}
        _emit_output(err, as_json, lambda: print(f"[ERROR] {exc}"))
        return err

    if order_type == "Limit" and not precio_limite:
        err = {"error": "Las ordenes Limit requieren --precio-limite", "testnet": testnet}
        _emit_output(err, as_json, lambda: print(f"[ERROR] {err['error']}"))
        return err

    if not _confirm_mainnet_or_abort(testnet, as_json):
        return {"cancelled": True, "testnet": testnet}

    params = {
        "category": "spot",
        "symbol": symbol,
        "side": lado,
        "orderType": order_type,
        "qty": str(cantidad),
    }
    if order_type == "Limit":
        params["price"] = str(precio_limite)
        params["timeInForce"] = "GTC"
    if sl:
        params["stopLoss"] = str(sl)
    if tp:
        params["takeProfit"] = str(tp)

    d = post_private("/order/create", params, key, sec, testnet)
    if "error" in d and "retCode" not in d:
        err_payload = {"error": d["error"], "testnet": testnet, "request": params}
        _emit_output(err_payload, as_json, lambda: print(f"[ERROR] {d['error']}"))
        return err_payload

    res_payload = {
        "retCode": d.get("retCode"),
        "retMsg": d.get("retMsg"),
        "orderId": d.get("result", {}).get("orderId"),
        "orderLinkId": d.get("result", {}).get("orderLinkId"),
        "testnet": testnet,
        "request": params,
    }

    def _print_order():
        print(f"Orden ({order_type}): retCode={res_payload['retCode']} msg={res_payload['retMsg']}")
        if res_payload["retCode"] == 0:
            print(f"  orderID: {res_payload['orderId']}")

    _emit_output(res_payload, as_json, _print_order)
    return res_payload


def cmd_conditional_order(
    symbol: str,
    lado: str,
    cantidad: str,
    trigger_price: str | None,
    kind: str,
    testnet: bool,
    env: dict,
    tipo: str = "Market",
    precio_limite: str | None = None,
    as_json: bool = False,
):
    """Crea orden condicional Stop-Loss o Take-Profit en Bybit v5 (sin retiros)."""
    key, sec = env.get("BYBIT_API_KEY", ""), env.get("BYBIT_API_SECRET", "")
    if not key or not sec:
        msg = {"error": "Sin claves en .env (BYBIT_API_KEY / BYBIT_API_SECRET)", "testnet": testnet}
        _emit_output(msg, as_json, lambda: print("[AVISO] Sin claves. Configura BYBIT_API_KEY y BYBIT_API_SECRET en .env"))
        return msg

    if not trigger_price:
        flag = "--sl" if kind == "StopLoss" else "--tp"
        err = {"error": f"Orden condicional {kind} requiere precio disparador ({flag} o --precio-limite)", "testnet": testnet}
        _emit_output(err, as_json, lambda: print(f"[ERROR] {err['error']}"))
        return err

    try:
        order_type = _normalize_order_type(tipo)
    except ValueError as exc:
        err = {"error": str(exc), "testnet": testnet}
        _emit_output(err, as_json, lambda: print(f"[ERROR] {exc}"))
        return err

    if order_type == "Limit" and not precio_limite:
        err = {"error": "Orden condicional Limit requiere --precio-limite", "testnet": testnet}
        _emit_output(err, as_json, lambda: print(f"[ERROR] {err['error']}"))
        return err

    if not _confirm_mainnet_or_abort(testnet, as_json):
        return {"cancelled": True, "testnet": testnet}

    params = {
        "category": "spot",
        "symbol": symbol,
        "side": lado,
        "orderType": order_type,
        "qty": str(cantidad),
        "triggerPrice": str(trigger_price),
        "orderFilter": "StopOrder",
        "stopOrderType": kind,
    }
    if order_type == "Limit":
        params["price"] = str(precio_limite)
        params["timeInForce"] = "GTC"

    d = post_private("/order/create", params, key, sec, testnet)
    if "error" in d and "retCode" not in d:
        err_payload = {"error": d["error"], "testnet": testnet, "request": params}
        _emit_output(err_payload, as_json, lambda: print(f"[ERROR] {d['error']}"))
        return err_payload

    res_payload = {
        "kind": kind,
        "retCode": d.get("retCode"),
        "retMsg": d.get("retMsg"),
        "orderId": d.get("result", {}).get("orderId"),
        "testnet": testnet,
        "request": params,
    }

    def _print_cond():
        print(f"Orden condicional {kind}: retCode={res_payload['retCode']} msg={res_payload['retMsg']}")
        if res_payload["retCode"] == 0:
            print(f"  orderID: {res_payload['orderId']}")

    _emit_output(res_payload, as_json, _print_cond)
    return res_payload


def main():
    ap = argparse.ArgumentParser(description="Adapter Bybit (publico + trading con claves)")
    ap.add_argument("--precio", type=str, help="Simbolo o lista separada por comas (ej: BTCUSDT,ETHUSDT,SOLUSDT)")
    ap.add_argument("--klines", action="store_true", help="Consultar velas historicas (/v5/market/kline)")
    ap.add_argument("--intervalo", default="15m", help="Temporalidad para klines (1m,5m,15m,1h,4h,1d)")
    ap.add_argument("--limite", type=int, default=100, help="Cantidad de velas para klines (default: 100)")
    ap.add_argument("--cartera", action="store_true", help="Consultar saldos de cartera UNIFIED")
    ap.add_argument("--moneda", type=str, default=None, help="Filtrar saldo en --cartera por moneda (ej: USDT)")
    ap.add_argument("--orden", action="store_true", help="Enviar orden Market o Limit en testnet")
    ap.add_argument("--stop-loss", action="store_true", help="Crear orden condicional Stop-Loss en testnet")
    ap.add_argument("--take-profit", action="store_true", help="Crear orden condicional Take-Profit en testnet")
    ap.add_argument("--symbol", default="BTCUSDT", help="Par de trading (default: BTCUSDT)")
    ap.add_argument("--lado", default="Buy", choices=["Buy", "Sell"], help="Lado de la orden")
    ap.add_argument("--cantidad", default="0.001", help="Cantidad de la orden")
    ap.add_argument("--tipo", default="Market", choices=["Market", "Limit", "OrdenLimite"], help="Tipo de orden")
    ap.add_argument("--precio-limite", type=str, default=None, help="Precio limite para orden Limit")
    ap.add_argument("--sl", type=str, default=None, help="Precio Stop-Loss")
    ap.add_argument("--tp", type=str, default=None, help="Precio Take-Profit")
    ap.add_argument("--json", action="store_true", help="Salida estructurada en formato JSON")
    a = ap.parse_args()

    env = load_env()
    testnet = env.get("BYBIT_TESTNET", "true").lower() != "false"

    if a.precio:
        cmd_precio(a.precio.upper(), testnet, as_json=a.json)
    elif a.klines:
        cmd_klines(a.symbol.upper(), intervalo=a.intervalo, limite=a.limite, testnet=testnet, as_json=a.json)
    elif a.cartera:
        cmd_cartera(testnet, env, moneda=a.moneda, as_json=a.json)
    elif a.orden:
        cmd_orden(
            a.symbol.upper(),
            a.lado,
            a.cantidad,
            testnet,
            env,
            tipo=a.tipo,
            precio_limite=a.precio_limite,
            sl=a.sl,
            tp=a.tp,
            as_json=a.json,
        )
    elif a.stop_loss:
        cmd_conditional_order(
            a.symbol.upper(),
            a.lado,
            a.cantidad,
            trigger_price=a.sl or a.precio_limite,
            kind="StopLoss",
            testnet=testnet,
            env=env,
            tipo=a.tipo,
            precio_limite=a.precio_limite,
            as_json=a.json,
        )
    elif a.take_profit:
        cmd_conditional_order(
            a.symbol.upper(),
            a.lado,
            a.cantidad,
            trigger_price=a.tp or a.precio_limite,
            kind="TakeProfit",
            testnet=testnet,
            env=env,
            tipo=a.tipo,
            precio_limite=a.precio_limite,
            as_json=a.json,
        )
    else:
        cmd_precio("BTCUSDT", testnet, as_json=a.json)


if __name__ == "__main__":
    main()
