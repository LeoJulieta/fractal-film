#!/usr/bin/env python3
"""Pruebas de A07 (M-06 endurecido) - Analizador de expresiones y nodos Code para n8n.
Uso: python test_a07_analizador_expresiones_code.py
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

A07 = Path(__file__).with_name("a07_analizador_expresiones_code.py")
RESULTADOS = []


def check(nombre, ok, detalle=""):
    RESULTADOS.append((nombre, ok, detalle))
    print("  [%s] %s%s" % ("PASS" if ok else "FAIL", nombre,
                       (" - " + detalle) if detalle else ""))


def hacer_workflow(tmpdir, nombre="wf.json", sobrescritos=None):
    wf = {
        "name": "workflow-test",
        "nodes": [
            {
                "id": "1",
                "name": "Nodo con expresion",
                "type": "n8n-nodes-base.httpRequest",
                "parameters": {
                    "url": "={{ $json.url }}",
                    "method": "GET"
                }
            },
            {
                "id": "2",
                "name": "Nodo Code",
                "type": "n8n-nodes-base.code",
                "parameters": {
                    "functionCode": "return items.map(i => ({ json: { hola: i.json.mundo } }));",
                    "jsCode": ""
                }
            },
            {
                "id": "3",
                "name": "Nodo estatico",
                "type": "n8n-nodes-base.set",
                "parameters": {
                    "values": {
                        "string": [{"name": "campo", "value": "valor fijo"}]
                    }
                }
            },
            {
                "id": "4",
                "name": "Code con expresion embargada",
                "type": "n8n-nodes-base.code",
                "parameters": {
                    "functionCode": "const x = '={{ $json.valor }}'; return x;"
                }
            }
        ],
        "connections": {},
        "active": False,
        "settings": {},
        "id": "wf-123",
        "tags": []
    }
    if sobrescritos:
        wf.update(sobrescritos)
    path = tmpdir / nombre
    path.write_text(json.dumps(wf), encoding="utf-8")
    return path, wf


def ejecutar_a07(directorio, workflow_rel):
    cmd = [sys.executable, str(A07), "--workflow", str(directorio / workflow_rel)]
    res = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
    return res


def test_a07_detecta_expresiones():
    """Un workflow con expresiones ={{...}} debe ser detectado."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        wf_path, _ = hacer_workflow(td)
        res = ejecutar_a07(td, "wf.json")
        salida = res.stdout + res.stderr
        ok = ("expresiones" in salida and res.returncode == 0)
        check("m06_detecta_expresiones", ok, "rc=" + str(res.returncode))


def test_a07_detecta_nodos_code():
    """Un workflow con nodos Code debe contarlos."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        wf_path, _ = hacer_workflow(td)
        res = ejecutar_a07(td, "wf.json")
        salida = res.stdout + res.stderr
        ok = ("nodos Code" in salida and res.returncode == 0)
        check("m06_detecta_nodos_code", ok, "rc=" + str(res.returncode))


def test_a07_detecta_riesgos_code():
    """Un nodo Code con require/import/env debe detectar riesgos."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        wf = {
            "name": "wf-riesgo",
            "nodes": [{
                "id": "1",
                "name": "Code riesgo",
                "type": "n8n-nodes-base.code",
                "parameters": {
                    "functionCode": "require('fs'); process.env.TOKEN; fetch('http://x'); return items;"
                }
            }],
            "connections": {},
            "active": False,
            "settings": {},
            "id": "wf-456",
            "tags": []
        }
        wf_path = td / "wf_riesgo.json"
        wf_path.write_text(json.dumps(wf), encoding="utf-8")
        res = ejecutar_a07(td, "wf_riesgo.json")
        salida = res.stdout + res.stderr
        ok = (res.returncode == 0 and "riesgos en Code:" in salida)
        check("m06_detecta_riesgos_code", ok, "rc=" + str(res.returncode))


def test_a07_workflow_sin_expresiones():
    """Un workflow sin expresiones debe reportar 0."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        wf = {
            "name": "wf-limpo",
            "nodes": [{
                "id": "1",
                "name": "Set estatico",
                "type": "n8n-nodes-base.set",
                "parameters": {"values": {"string": [{"name": "a", "value": "1"}]}}
            }],
            "connections": {},
            "active": False,
            "settings": {},
            "id": "wf-789",
            "tags": []
        }
        wf_path = td / "wf_limpo.json"
        wf_path.write_text(json.dumps(wf), encoding="utf-8")
        res = ejecutar_a07(td, "wf_limpo.json")
        salida = res.stdout + res.stderr
        ok = (res.returncode == 0 and "nodos Code: 0" in salida)
        check("m06_workflow_sin_expresiones", ok, "rc=" + str(res.returncode))


def test_a07_json_invalido():
    """JSON invalido debe fallar con returncode 0 (manejo interno)."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "roto.json").write_text("{ no es json", encoding="utf-8")
        res = ejecutar_a07(td, "roto.json")
        ok = res.returncode == 0
        check("m06_json_invalido_no_crash", ok, "rc=" + str(res.returncode))


def test_a07_archivo_no_existe():
    """Archivo inexistente debe retornar 0."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        res = ejecutar_a07(td, "no_existe.json")
        ok = res.returncode == 0
        check("m06_archivo_no_existe", ok, "rc=" + str(res.returncode))


def test_informe_y_receipt_generados():
    """Después de analizar, deben existir informe y receipt."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        wf_path, _ = hacer_workflow(td)
        res = ejecutar_a07(td, "wf.json")
        base = Path(__file__).resolve().parent.parent.parent
        dir_inf = base / "out" / "atomic" / "a07_informes"
        dir_rec = base / "out" / "atomic" / "a07_receipts"
        informes = list(dir_inf.glob("*.md")) if dir_inf.exists() else []
        receipts = list(dir_rec.glob("*.json")) if dir_rec.exists() else []
        ok = len(informes) >= 1 and len(receipts) >= 1
        check("m06_informe_y_receipt_generados", ok,
              "informes=" + str(len(informes)) + " receipts=" + str(len(receipts)))


def main():
    print("Pruebas de A07 (M-06 endurecido) - Analizador expresiones y nodos Code")
    print("A07:", A07)
    tests = [
        test_a07_detecta_expresiones,
        test_a07_detecta_nodos_code,
        test_a07_detecta_riesgos_code,
        test_a07_workflow_sin_expresiones,
        test_a07_json_invalido,
        test_a07_archivo_no_existe,
        test_informe_y_receipt_generados,
    ]
    fallos = 0
    for t in tests:
        try:
            t()
        except Exception as exc:
            fallos += 1
            check(t.__name__, False, "excepcion:" + str(exc))

    total = len(RESULTADOS)
    pasados = sum(1 for _, ok, _ in RESULTADOS if ok)
    print()
    print("RESULTADO: %d/%d pruebas pasadas" % (pasados, total))
    if fallos:
        print("ALGUNAS PRUEBAS FALLARON")
        return 1
    print("TODAS LAS PRUEBAS PASARON")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
