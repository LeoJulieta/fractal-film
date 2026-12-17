#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Pruebas unitarias offline (sin llamadas de red ni dinero real) para:
  - A1-A7: scripts/bybit_adapter.py
  - B1-B7: scripts/bybit_estrategias_demo.py
  - C1:    scripts/profit_tracker.py
"""
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import bybit_adapter
import bybit_estrategias_demo
import profit_tracker


class _FakeResponse:
    def __init__(self, payload: dict):
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def _make_klines(closes: list[float], start_ts: int = 1700000000000, step_ms: int = 900000):
    """Genera lista de velas en orden inverso (mas nueva primero) como Bybit v5."""
    rows = []
    for i, c in enumerate(closes):
        ts = start_ts + i * step_ms
        rows.append([
            str(ts),
            f"{c * 0.999:.4f}",
            f"{c * 1.005:.4f}",
            f"{c * 0.995:.4f}",
            f"{c:.4f}",
            "100.5",
            f"{c * 100.5:.2f}",
        ])
    rows.reverse()
    return rows


class TestBybitAdapter(unittest.TestCase):
    def test_a1_precio_single_and_multi_text_and_json(self):
        single_resp = {
            "retCode": 0,
            "result": {
                "list": [{
                    "symbol": "BTCUSDT",
                    "bid1Price": "60000.0",
                    "ask1Price": "60010.0",
                    "lastPrice": "60005.0",
                    "price24hPcnt": "0.025",
                    "turnover24h": "1500000.0",
                }]
            },
        }
        multi_resp = {
            "retCode": 0,
            "result": {
                "list": [
                    {
                        "symbol": "SOLUSDT",
                        "bid1Price": "150.0",
                        "ask1Price": "150.2",
                        "lastPrice": "150.1",
                        "price24hPcnt": "0.05",
                        "turnover24h": "500000.0",
                    },
                    {
                        "symbol": "BTCUSDT",
                        "bid1Price": "60000.0",
                        "ask1Price": "60010.0",
                        "lastPrice": "60005.0",
                        "price24hPcnt": "0.025",
                        "turnover24h": "1500000.0",
                    },
                    {
                        "symbol": "ETHUSDT",
                        "bid1Price": "3000.0",
                        "ask1Price": "3002.0",
                        "lastPrice": "3001.0",
                        "price24hPcnt": "-0.01",
                        "turnover24h": "900000.0",
                    },
                ]
            },
        }

        with patch.object(bybit_adapter, "get_public", return_value=single_resp) as m_pub:
            buf = io.StringIO()
            with redirect_stdout(buf):
                res = bybit_adapter.cmd_precio("BTCUSDT", True)
            self.assertEqual(res["symbol"], "BTCUSDT")
            self.assertIn("PRECIO EN VIVO BTCUSDT", buf.getvalue())
            m_pub.assert_called_with("/market/tickers", {"category": "spot", "symbol": "BTCUSDT"}, True)

        with patch.object(bybit_adapter, "get_public", return_value=multi_resp):
            buf_tbl = io.StringIO()
            with redirect_stdout(buf_tbl):
                res_multi = bybit_adapter.cmd_precio("BTCUSDT,ETHUSDT,SOLUSDT", True, as_json=False)
            self.assertEqual([x["symbol"] for x in res_multi], ["BTCUSDT", "ETHUSDT", "SOLUSDT"])
            self.assertIn("BTCUSDT", buf_tbl.getvalue())
            self.assertIn("SOLUSDT", buf_tbl.getvalue())

            buf_json = io.StringIO()
            with redirect_stdout(buf_json):
                bybit_adapter.cmd_precio("BTCUSDT,ETHUSDT,SOLUSDT", True, as_json=True)
            parsed = json.loads(buf_json.getvalue())
            self.assertIsInstance(parsed, list)
            self.assertEqual(len(parsed), 3)
            self.assertEqual(parsed[1]["symbol"], "ETHUSDT")

    def test_a2_klines_mapping_sorting_and_cli(self):
        self.assertEqual(bybit_adapter.map_interval_to_bybit("15m"), "15")
        self.assertEqual(bybit_adapter.map_interval_to_bybit("1h"), "60")
        self.assertEqual(bybit_adapter.map_interval_to_bybit("4h"), "240")
        self.assertEqual(bybit_adapter.map_interval_to_bybit("1d"), "D")
        self.assertEqual(bybit_adapter.map_interval_to_bybit("1M"), "M")
        with self.assertRaises(ValueError):
            bybit_adapter.map_interval_to_bybit("99x")

        raw = {"retCode": 0, "result": {"list": _make_klines([100.0, 102.0, 105.0])}}
        with patch.object(bybit_adapter, "get_public", return_value=raw) as m_pub:
            buf = io.StringIO()
            with redirect_stdout(buf):
                res = bybit_adapter.cmd_klines("BTCUSDT", intervalo="1h", limite=50, testnet=True, as_json=True)
            m_pub.assert_called_once_with(
                "/market/kline",
                {"category": "spot", "symbol": "BTCUSDT", "interval": "60", "limit": 50},
                True,
            )
            parsed = json.loads(buf.getvalue())
            self.assertEqual(parsed["count"], 3)
            self.assertEqual([k["close"] for k in parsed["klines"]], [100.0, 102.0, 105.0])
            self.assertEqual(res["bybit_interval"], "60")

    def test_a3_a4_orders_limit_sl_tp_and_conditional(self):
        env = {"BYBIT_API_KEY": "test_key", "BYBIT_API_SECRET": "test_sec", "BYBIT_TESTNET": "true"}

        # Limit order without --precio-limite fails safely
        buf_err = io.StringIO()
        with redirect_stdout(buf_err):
            err = bybit_adapter.cmd_orden("BTCUSDT", "Buy", "0.001", True, env, tipo="Limit", as_json=True)
        self.assertIn("error", err)

        # Limit order with SL and TP
        ok_resp = {"retCode": 0, "retMsg": "OK", "result": {"orderId": "ord-123", "orderLinkId": "lnk-1"}}
        with patch.object(bybit_adapter, "post_private", return_value=ok_resp) as m_post:
            buf = io.StringIO()
            with redirect_stdout(buf):
                res = bybit_adapter.cmd_orden(
                    "BTCUSDT", "Buy", "0.001", True, env,
                    tipo="Limit", precio_limite="59000", sl="57000", tp="64000", as_json=True
                )
            self.assertEqual(res["orderId"], "ord-123")
            sent_params = m_post.call_args[0][1]
            self.assertEqual(sent_params["orderType"], "Limit")
            self.assertEqual(sent_params["price"], "59000")
            self.assertEqual(sent_params["timeInForce"], "GTC")
            self.assertEqual(sent_params["stopLoss"], "57000")
            self.assertEqual(sent_params["takeProfit"], "64000")

        # Conditional StopLoss & TakeProfit orders
        with patch.object(bybit_adapter, "post_private", return_value=ok_resp) as m_post:
            buf_sl = io.StringIO()
            with redirect_stdout(buf_sl):
                res_sl = bybit_adapter.cmd_conditional_order(
                    "BTCUSDT", "Sell", "0.001", "57000", "StopLoss", True, env, as_json=True
                )
            self.assertEqual(res_sl["kind"], "StopLoss")
            sl_params = m_post.call_args[0][1]
            self.assertEqual(sl_params["orderFilter"], "StopOrder")
            self.assertEqual(sl_params["stopOrderType"], "StopLoss")
            self.assertEqual(sl_params["triggerPrice"], "57000")

            buf_tp = io.StringIO()
            with redirect_stdout(buf_tp):
                res_tp = bybit_adapter.cmd_conditional_order(
                    "BTCUSDT", "Sell", "0.001", "65000", "TakeProfit", True, env, as_json=True
                )
            self.assertEqual(res_tp["kind"], "TakeProfit")
            tp_params = m_post.call_args[0][1]
            self.assertEqual(tp_params["stopOrderType"], "TakeProfit")
            self.assertEqual(tp_params["triggerPrice"], "65000")

        # Verify no withdrawal capability exists in adapter
        src = (SCRIPTS_DIR / "bybit_adapter.py").read_text(encoding="utf-8")
        self.assertNotIn("/asset/withdraw", src)

    def test_a5_cartera_filter_by_moneda(self):
        env = {"BYBIT_API_KEY": "k", "BYBIT_API_SECRET": "s"}
        wallet_resp = {
            "retCode": 0,
            "result": {
                "list": [{
                    "coins": [
                        {"coin": "USDT", "walletBalance": "100.5", "availableToWithdraw": "80.0", "locked": "20.5"},
                        {"coin": "BTC", "walletBalance": "0.5", "availableToWithdraw": "0.5"},
                        {"coin": "ETH", "walletBalance": "0", "availableToWithdraw": "0"},
                    ]
                }]
            },
        }
        with patch.object(bybit_adapter, "get_private", return_value=wallet_resp):
            buf_all = io.StringIO()
            with redirect_stdout(buf_all):
                res_all = bybit_adapter.cmd_cartera(True, env, as_json=True)
            self.assertEqual([c["coin"] for c in res_all["coins"]], ["USDT", "BTC"])

            buf_usdt = io.StringIO()
            with redirect_stdout(buf_usdt):
                res_usdt = bybit_adapter.cmd_cartera(True, env, moneda="usdt", as_json=True)
            parsed = json.loads(buf_usdt.getvalue())
            self.assertEqual(parsed["moneda"], "USDT")
            self.assertEqual(len(parsed["coins"]), 1)
            self.assertEqual(parsed["coins"][0]["walletBalance"], 100.5)
            self.assertEqual(parsed["coins"][0]["availableToWithdraw"], 80.0)
            self.assertEqual(parsed["coins"][0]["locked"], 20.5)
            self.assertEqual(res_usdt["coins"][0]["coin"], "USDT")

    def test_a6_retry_backoff_on_429_and_timeout(self):
        err_429 = urllib.error.HTTPError("http://x", 429, "Too Many Requests", {}, None)
        timeout_err = TimeoutError("timed out")

        # Recovers on 3rd attempt
        with patch("urllib.request.urlopen", side_effect=[err_429, timeout_err, _FakeResponse({"retCode": 0})]), \
             patch("time.sleep") as m_sleep:
            res = bybit_adapter.get_public("/market/tickers", {"category": "spot"}, True)
        self.assertEqual(res, {"retCode": 0})
        self.assertEqual(m_sleep.call_count, 2)
        self.assertEqual(m_sleep.call_args_list[0][0][0], 0.5)
        self.assertEqual(m_sleep.call_args_list[1][0][0], 1.0)

        # Exhausts 3 attempts on get_private
        with patch("urllib.request.urlopen", side_effect=[err_429, err_429, err_429]), \
             patch("time.sleep") as m_sleep:
            res_priv = bybit_adapter.get_private("/account/wallet-balance", {"accountType": "UNIFIED"}, "k", "s", True)
        self.assertIn("error", res_priv)
        self.assertEqual(m_sleep.call_count, 2)

        # Does NOT retry non-retryable 400 error
        err_400 = urllib.error.HTTPError("http://x", 400, "Bad Request", {}, None)
        with patch("urllib.request.urlopen", side_effect=[err_400]), \
             patch("time.sleep") as m_sleep:
            res_400 = bybit_adapter.get_public("/market/tickers", {"category": "spot"}, True)
        self.assertIn("error", res_400)
        m_sleep.assert_not_called()

    def test_a7_cli_json_flag_all_commands(self):
        single_resp = {
            "retCode": 0,
            "result": {"list": [{"symbol": "BTCUSDT", "bid1Price": "60000", "ask1Price": "60001", "lastPrice": "60000", "price24hPcnt": "0.01", "turnover24h": "100"}]},
        }
        klines_resp = {"retCode": 0, "result": {"list": _make_klines([60000.0, 60100.0])}}
        wallet_resp = {"retCode": 0, "result": {"list": [{"coins": [{"coin": "USDT", "walletBalance": "100", "availableToWithdraw": "90"}]}]}}
        order_resp = {"retCode": 0, "retMsg": "OK", "result": {"orderId": "id-1", "orderLinkId": "lnk-1"}}
        env_mock = {"BYBIT_API_KEY": "k", "BYBIT_API_SECRET": "s", "BYBIT_TESTNET": "true"}

        cases = [
            (["bybit_adapter.py", "--precio", "BTCUSDT", "--json"], lambda d: self.assertEqual(d["symbol"], "BTCUSDT")),
            (["bybit_adapter.py", "--klines", "--symbol", "BTCUSDT", "--intervalo", "15m", "--limite", "2", "--json"], lambda d: self.assertEqual(d["count"], 2)),
            (["bybit_adapter.py", "--cartera", "--moneda", "USDT", "--json"], lambda d: self.assertEqual(d["coins"][0]["coin"], "USDT")),
            (["bybit_adapter.py", "--orden", "--symbol", "BTCUSDT", "--lado", "Buy", "--cantidad", "0.001", "--tipo", "Limit", "--precio-limite", "59000", "--json"], lambda d: self.assertEqual(d["orderId"], "id-1")),
            (["bybit_adapter.py", "--stop-loss", "--symbol", "BTCUSDT", "--lado", "Sell", "--cantidad", "0.001", "--sl", "57000", "--json"], lambda d: self.assertEqual(d["kind"], "StopLoss")),
            (["bybit_adapter.py", "--take-profit", "--symbol", "BTCUSDT", "--lado", "Sell", "--cantidad", "0.001", "--tp", "65000", "--json"], lambda d: self.assertEqual(d["kind"], "TakeProfit")),
        ]

        def fake_get_public(endpoint, params, testnet):
            return klines_resp if endpoint == "/market/kline" else single_resp

        with patch.object(bybit_adapter, "load_env", return_value=env_mock), \
             patch.object(bybit_adapter, "get_public", side_effect=fake_get_public), \
             patch.object(bybit_adapter, "get_private", return_value=wallet_resp), \
             patch.object(bybit_adapter, "post_private", return_value=order_resp):
            for argv, assertion in cases:
                with patch.object(sys, "argv", argv):
                    buf = io.StringIO()
                    with redirect_stdout(buf):
                        bybit_adapter.main()
                    parsed = json.loads(buf.getvalue())
                    assertion(parsed)


class TestBybitEstrategiasDemo(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self._orig_bybit_dir = bybit_estrategias_demo.BYBIT_DIR
        bybit_estrategias_demo.BYBIT_DIR = self.tmp_dir

    def tearDown(self):
        bybit_estrategias_demo.BYBIT_DIR = self._orig_bybit_dir
        self._tmp.cleanup()

    def test_b1_triangular_4_patas_and_b7_viability(self):
        # Case 1: Profitable (> 0.2% net after 0.4% fees) -> viable=True, registered=True
        # Route: 1000 USDT -> BTC (ask 50000 => 0.02 BTC) -> ETH (ETHBTC ask 0.05 => 0.4 ETH)
        # -> SOL (via liquid bridge ETH->USDT@3000=1200, USDT->SOL@100=12 SOL) -> USDT (SOL bid 100 => 1200 USDT)
        profitable_tickers = {
            "retCode": 0,
            "result": {
                "list": [
                    {"symbol": "BTCUSDT", "bid1Price": "50000", "ask1Price": "50000", "lastPrice": "50000", "turnover24h": "1", "price24hPcnt": "0"},
                    {"symbol": "ETHUSDT", "bid1Price": "3000", "ask1Price": "3000", "lastPrice": "3000", "turnover24h": "1", "price24hPcnt": "0"},
                    {"symbol": "SOLUSDT", "bid1Price": "100", "ask1Price": "100", "lastPrice": "100", "turnover24h": "1", "price24hPcnt": "0"},
                    {"symbol": "ETHBTC", "bid1Price": "0.05", "ask1Price": "0.05", "lastPrice": "0.05", "turnover24h": "1", "price24hPcnt": "0"},
                ]
            },
        }
        with patch.object(bybit_estrategias_demo, "get_public_tickers", return_value=profitable_tickers):
            res = bybit_estrategias_demo.estrategia_triangular_4_patas()
        self.assertTrue(res["viable"])
        self.assertTrue(res["registrada"])
        self.assertGreater(res["retorno_neto_pct"], 0.2)
        self.assertTrue((self.tmp_dir / "estrategias_demo.jsonl").exists())

        # Case 2: Non-profitable (realistic tight spreads) -> viable=False, NOT appended
        (self.tmp_dir / "estrategias_demo.jsonl").unlink()
        flat_tickers = {
            "retCode": 0,
            "result": {
                "list": [
                    {"symbol": "BTCUSDT", "bid1Price": "60000", "ask1Price": "60010", "lastPrice": "60005", "turnover24h": "1", "price24hPcnt": "0"},
                    {"symbol": "ETHUSDT", "bid1Price": "3000", "ask1Price": "3001", "lastPrice": "3000.5", "turnover24h": "1", "price24hPcnt": "0"},
                    {"symbol": "SOLUSDT", "bid1Price": "150", "ask1Price": "150.1", "lastPrice": "150.05", "turnover24h": "1", "price24hPcnt": "0"},
                ]
            },
        }
        with patch.object(bybit_estrategias_demo, "get_public_tickers", return_value=flat_tickers):
            res_flat = bybit_estrategias_demo.estrategia_triangular_4_patas()
        self.assertFalse(res_flat["viable"])
        self.assertFalse(res_flat["registrada"])
        self.assertTrue(res_flat["cruce_liquido"]["btc_eth"])
        self.assertFalse((self.tmp_dir / "estrategias_demo.jsonl").exists())

    def test_b2_par_trading_klines_and_fallback(self):
        # 20 candles with stable ratio ~0.05, last candle spikes to 0.06 -> high positive z-score
        btc_closes = [60000.0] * 20
        eth_closes = [3000.0] * 19 + [3600.0]
        ka = {"retCode": 0, "klines": [{"close": c} for c in eth_closes]}
        kb = {"retCode": 0, "klines": [{"close": c} for c in btc_closes]}
        with patch.object(bybit_estrategias_demo, "get_public_klines", side_effect=[ka, kb]):
            res = bybit_estrategias_demo.estrategia_par_trading()
        self.assertEqual(res["fuente"], "klines_reales")
        self.assertEqual(res["senal"], "SHORT_ETH_LONG_BTC")
        self.assertGreater(res["z_score"], 2.0)
        self.assertTrue(res["viable"])

        # Fallback when klines fail
        with patch.object(bybit_estrategias_demo, "get_public_klines", return_value={"retCode": -1, "klines": []}), \
             patch.object(bybit_estrategias_demo, "get_public_tickers", return_value={"retCode": -1, "result": {"list": []}}):
            res_fb = bybit_estrategias_demo.estrategia_par_trading()
        self.assertEqual(res_fb["fuente"], "fallback_simulado")
        self.assertEqual(res_fb["resultado"], "demo")

    def test_b3_grid_simulation(self):
        # Oscillating closes crossing grid levels multiple times
        closes = [60000, 58500, 61500, 58500, 61500, 58500, 61500]
        kres = {"retCode": 0, "klines": [{"close": float(c)} for c in closes]}
        with patch.object(bybit_estrategias_demo, "get_public_klines", return_value=kres):
            res = bybit_estrategias_demo.estrategia_grid(capital_usdt=1000.0, niveles=5, rango_pct=0.04)
        self.assertEqual(res["fuente"], "klines_reales")
        self.assertGreater(res["ciclos_cerrados"], 0)
        self.assertGreater(res["ganancia_neta"], 0)
        self.assertTrue(res["viable"])

    def test_b4_dca_simulation_and_profit_tracker(self):
        # Rising market over 12 weeks -> net gain > 0.2%
        klines = [{"close": 50000.0 + i * 1000.0} for i in range(12)]
        kres = {"retCode": 0, "klines": klines}
        with tempfile.TemporaryDirectory() as pt_tmp:
            pt_dir = Path(pt_tmp)
            with patch.object(profit_tracker, "TRANSACTIONS_FILE", pt_dir / "tx.jsonl"), \
                 patch.object(profit_tracker, "DAILY_SUMMARY_FILE", pt_dir / "summary.json"), \
                 patch.object(bybit_estrategias_demo, "get_public_klines", return_value=kres):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    res = bybit_estrategias_demo.estrategia_dca(semanas=12, monto_semanal_usdt=10.0)
                self.assertTrue(res["viable"])
                self.assertGreater(res["ganancia_neta"], 0)
                records = profit_tracker.load_all_records()
                self.assertEqual(len(records), 1)
                self.assertEqual(records[0]["category"], "bybit_demo")

    def test_b5_staking_apy(self):
        res_ok = bybit_estrategias_demo.estrategia_staking(moneda="USDT", capital=1000.0, apy_pct=5.0, dias=30)
        self.assertTrue(res_ok["viable"])
        self.assertGreater(res_ok["recompensa_compuesta"], 4.0)

        res_short = bybit_estrategias_demo.estrategia_staking(moneda="USDT", capital=1000.0, apy_pct=5.0, dias=7)
        self.assertFalse(res_short["viable"])
        self.assertFalse(res_short["registrada"])

    def test_b6_multi_temporalidad_real_and_fallback(self):
        klines_up = {"retCode": 0, "klines": [{"close": 60000.0, "high": 60100.0, "low": 59900.0}, {"close": 61000.0, "high": 61200.0, "low": 60000.0}]}
        with patch.object(bybit_estrategias_demo, "get_public_klines", return_value=klines_up):
            res_real = bybit_estrategias_demo.estrategia_multi_temporalidad_simulada()
        self.assertEqual(res_real["fuente"], "klines_reales")
        self.assertEqual(len(res_real["niveles"]), 6)
        self.assertEqual(res_real["niveles"]["15m"]["tendencia"], "alcista")

        ticker_ok = {"retCode": 0, "result": {"list": [{"symbol": "BTCUSDT", "bid1Price": "60000", "ask1Price": "60010", "lastPrice": "60005", "turnover24h": "10", "price24hPcnt": "0"}]}}
        with patch.object(bybit_estrategias_demo, "get_public_klines", return_value={"retCode": -1, "klines": []}), \
             patch.object(bybit_estrategias_demo, "get_public_tickers", return_value=ticker_ok):
            res_fb = bybit_estrategias_demo.estrategia_multi_temporalidad_simulada()
        self.assertEqual(res_fb["fuente"], "fallback_simulado")
        self.assertEqual(len(res_fb["niveles"]), 6)

    def test_ejecutar_todo_preserves_resumen_schema(self):
        ticker_resp = {
            "retCode": 0,
            "result": {
                "list": [
                    {"symbol": "BTCUSDT", "bid1Price": "60000", "ask1Price": "60010", "lastPrice": "60005", "turnover24h": "100", "price24hPcnt": "0.01"},
                    {"symbol": "ETHUSDT", "bid1Price": "3000", "ask1Price": "3001", "lastPrice": "3000.5", "turnover24h": "100", "price24hPcnt": "0.01"},
                    {"symbol": "SOLUSDT", "bid1Price": "150", "ask1Price": "150.1", "lastPrice": "150.05", "turnover24h": "100", "price24hPcnt": "0.01"},
                ]
            },
        }
        with tempfile.TemporaryDirectory() as pt_tmp:
            pt_dir = Path(pt_tmp)
            with patch.object(profit_tracker, "TRANSACTIONS_FILE", pt_dir / "tx.jsonl"), \
                 patch.object(profit_tracker, "DAILY_SUMMARY_FILE", pt_dir / "summary.json"), \
                 patch.object(bybit_estrategias_demo, "get_public_tickers", return_value=ticker_resp), \
                 patch.object(bybit_estrategias_demo, "get_public_klines", return_value={"retCode": -1, "klines": []}):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    resumen = bybit_estrategias_demo.ejecutar_todo()
        self.assertEqual(resumen["modo"], "TESTNET_DEMO")
        for key in ("arbitraje_spot", "triangular", "triangular_4_patas", "par_trading", "grid", "dca", "staking", "multi_temporalidad", "cartera_testnet"):
            self.assertIn(key, resumen["resultados"])
        saved = json.loads((self.tmp_dir / "resumen_estrategias.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["modo"], "TESTNET_DEMO")


class TestProfitTrackerC1(unittest.TestCase):
    def test_c1_bybit_demo_category_and_filter_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            tx_file = tmp_dir / "transactions.jsonl"
            sum_file = tmp_dir / "daily_summary.json"
            with patch.object(profit_tracker, "TRANSACTIONS_FILE", tx_file), \
                 patch.object(profit_tracker, "DAILY_SUMMARY_FILE", sum_file):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    profit_tracker.record_attempt("E1", "E", "BTC", 1.0, 0.5, "success", "Manual")
                    profit_tracker.record_attempt("B1", "bybit_demo", "ETHUSDT", 2.0, 1.25, "success", "Bybit Testnet")
                    profit_tracker.record_attempt("B2", "bybit_demo", "SOLUSDT", 0.5, 0.0, "skipped", "Bybit Testnet")

                full_rep = profit_tracker.generate_report()
                self.assertEqual(full_rep["total_attempts"], 3)
                self.assertAlmostEqual(full_rep["total_actual_profit_usd"], 1.75)

                bybit_rep = profit_tracker.generate_report(category_filter="bybit_demo")
                self.assertEqual(bybit_rep["category_filter"], "bybit_demo")
                self.assertEqual(bybit_rep["total_attempts"], 2)
                self.assertAlmostEqual(bybit_rep["total_actual_profit_usd"], 1.25)
                self.assertEqual(bybit_rep["successful_executions"], 1)
                self.assertEqual(bybit_rep["failed_or_skipped"], 1)

                # Test CLI --report --filter-category bybit_demo
                with patch.object(sys, "argv", ["profit_tracker.py", "--report", "--filter-category", "bybit_demo"]):
                    cli_buf = io.StringIO()
                    with redirect_stdout(cli_buf):
                        profit_tracker.main()
                self.assertIn("Filtro categoría: bybit_demo", cli_buf.getvalue())
                self.assertIn("Total de intentos: 2", cli_buf.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
