#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Pruebas unitarias offline para scripts/llm-router.py (sin red ni sockets)."""
import importlib.util
import io
import json
import os
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
ROUTER_PATH = ROOT / "scripts" / "llm-router.py"

spec = importlib.util.spec_from_file_location("llm_router", ROUTER_PATH)
llm_router = importlib.util.module_from_spec(spec)
spec.loader.exec_module(llm_router)


class FakeHTTPResponse:
    def __init__(self, status, payload_dict, headers=None):
        self.status = status
        self._buf = io.BytesIO(json.dumps(payload_dict).encode("utf-8"))
        self.headers = headers or {"Content-Type": "application/json"}

    def read(self, n=-1):
        return self._buf.read(n)


class TestLLMRouter(unittest.TestCase):
    def setUp(self):
        llm_router._health.clear()
        llm_router._model_health.clear()

    def test_default_backends_include_openrouter_nvidia_gemini(self):
        names = [b["name"] for b in llm_router.BACKENDS]
        for expected in ("kaggle", "groq", "openrouter", "nvidia", "gemini", "omniroute", "ollama"):
            self.assertIn(expected, names)
        openrouter = next(b for b in llm_router.BACKENDS if b["name"] == "openrouter")
        self.assertIn("particle-ai/particle-1:free", openrouter["models"])

    def test_pool_rotation_on_429_and_404(self):
        os.environ["TEST_MOCK_KEY"] = "secret-test"
        backend = {
            "name": "openrouter-mock",
            "kind": "openai",
            "base_url": "https://openrouter.ai/api/v1",
            "api_key_env": "TEST_MOCK_KEY",
            "models": ["model-429", "model-404", "particle-ai/particle-1:free"],
        }
        called_models = []

        def fake_urlopen(req, timeout=180):
            body = json.loads(req.data.decode("utf-8"))
            model = body.get("model", "")
            called_models.append(model)
            if model == "model-429":
                raise urllib.error.HTTPError(
                    req.full_url,
                    429,
                    "Too Many Requests",
                    {},
                    io.BytesIO(b'{"error":{"message":"Rate limit exceeded"}}'),
                )
            if model == "model-404":
                raise urllib.error.HTTPError(
                    req.full_url,
                    404,
                    "Not Found",
                    {},
                    io.BytesIO(b'{"error":{"message":"Model not found"}}'),
                )
            return FakeHTTPResponse(
                200,
                {
                    "id": "mock-1",
                    "model": model,
                    "choices": [{"message": {"role": "assistant", "content": f"ok:{model}"}}],
                },
            )

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = llm_router.try_backend(
                backend,
                {"messages": [{"role": "user", "content": "hola"}], "stream": False},
            )

        self.assertIsNotNone(res)
        status, _, stream = res
        self.assertEqual(status, 200)
        data = json.loads(stream.read().decode("utf-8"))
        self.assertEqual(data["choices"][0]["message"]["content"], "ok:particle-ai/particle-1:free")
        self.assertEqual(called_models, ["model-429", "model-404", "particle-ai/particle-1:free"])
        self.assertFalse(llm_router.model_healthy("openrouter-mock", "model-429"))
        self.assertTrue(llm_router.model_healthy("openrouter-mock", "particle-ai/particle-1:free"))

    def test_client_400_non_retryable_does_not_failover_backend(self):
        os.environ["TEST_MOCK_KEY"] = "secret-test"
        backend = {
            "name": "client-err-mock",
            "kind": "openai",
            "base_url": "https://example.invalid/v1",
            "api_key_env": "TEST_MOCK_KEY",
            "models": ["m1", "m2"],
        }

        def fake_urlopen(req, timeout=180):
            raise urllib.error.HTTPError(
                req.full_url,
                400,
                "Bad Request",
                {"Content-Type": "application/json"},
                io.BytesIO(b'{"error":"invalid temperature"}'),
            )

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = llm_router.try_backend(backend, {"messages": []})

        self.assertIsNotNone(res)
        status, _, stream = res
        self.assertEqual(status, 400)
        self.assertIn(b"invalid temperature", next(stream))

    def test_missing_api_key_skips_backend(self):
        os.environ.pop("MISSING_ROUTER_KEY", None)
        backend = {
            "name": "no-key-mock",
            "kind": "openai",
            "base_url": "https://example.invalid/v1",
            "api_key_env": "MISSING_ROUTER_KEY",
            "models": ["particle-ai/particle-1:free"],
        }
        with mock.patch("urllib.request.urlopen") as m_open:
            res = llm_router.try_backend(
                backend,
                {"messages": [{"role": "user", "content": "hola"}]},
            )
        self.assertIsNone(res)
        m_open.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
