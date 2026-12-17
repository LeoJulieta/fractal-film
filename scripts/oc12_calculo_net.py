#!/usr/bin/env python3
"""OC-12 Tarea 3 — Cálculo del neto sobre USD 50 con comisiones verificadas.
Fuentes: payoneer.com/pricing (1-ene-2026), wise.com/ar/pricing (2026-12-03).
Costo $0, sin red, sin efectos. Uso: python scripts/oc12_calculo_net.py
"""
import sys

BRUTO = 50.00

def payoneer(ruta="eu_bank", min_retiro=0.0):
    """Neto Payoneer. ruta: eu_bank(1%) o receiving_nonlocal(1% min 1)."""
    # Recepción
    if ruta == "eu_bank":
        recv = BRUTO * 0.01
    else:  # cuenta receptora moneda no local: 1% min 1.00 USD
        recv = max(BRUTO * 0.01, 1.00)
    # Mover saldo entre balances (solo si conversión) — se asume conversión
    move = BRUTO * 0.005
    # Retiro a banco AR: 1.2%–4% (Argentina NO tiene cargo fijo 1.50)
    retiro_pct = BRUTO * 0.04  # peor caso publicado
    retiro = max(retiro_pct, min_retiro) if min_retiro else retiro_pct
    neto = BRUTO - recv - move - retiro
    return neto, {"recepcion": recv, "move_balances": move, "retiro": retiro}

def wise(ruta="eur_local"):
    """Neto Wise. rutas: eur_local (SEPA gratis), eur_swift (2.39 EUR fijo),
    usd_swift (6.11 USD fijo). Conversión est. 0.5%, retiro a AR est. 1.0%. """
    if ruta == "eur_local":
        recv = 0.0
    elif ruta == "eur_swift":
        recv = 2.39 * 1.08  # EUR->USD aprox para el ejemplo (ojo: estimado)
    elif ruta == "usd_swift":
        recv = 6.11
    else:
        raise ValueError(ruta)
    conv = (BRUTO - recv) * 0.005   # conversión estimada 0.5%
    retiro = (BRUTO - recv - conv) * 0.010  # retiro a AR estimado 1.0%
    neto = BRUTO - recv - conv - retiro
    return neto, {"recepcion": recv, "conversion": conv, "retiro": retiro}

def main():
    print(f"BRUTO: USD {BRUTO:.2f}\n")
    print("=== PAYONEER (oficial 1-ene-2026) ===")
    for ruta in ("eu_bank", "receiving_nonlocal"):
        n, d = payoneer(ruta)
        print(f"  {ruta}: neto USD {n:.2f}  (recv {d['recepcion']:.2f} + "
              f"move {d['move_balances']:.2f} + retiro4% {d['retiro']:.2f})")
    n_min, d_min = payoneer("eu_bank", min_retiro=20.00)
    print(f"  CON MINIMO RETIRO 20 USD: neto USD {n_min:.2f}  <-- posible bloqueo")
    print("  (+ cuota anual 29.95 USD si <6.000 USD recibidos/12m — fuera de transacción)")

    print("\n=== WISE (oficial wise.com/ar/pricing) ===")
    for ruta in ("eur_local", "eur_swift", "usd_swift"):
        n, d = wise(ruta)
        print(f"  {ruta}: neto USD {n:.2f}  (recv {d['recepcion']:.2f} + "
              f"conv {d['conversion']:.2f} + retiro {d['retiro']:.2f})")
    print("  (conv/retiro = estimaciones; tarifas dinámicas -> verificar en calculadora)")

    print("\n=== COMPARATIVA NETO ===")
    opciones = {
        "Payoneer caso normal": payoneer("eu_bank")[0],
        "Payoneer peor caso (min 20)": n_min,
        "Wise EUR local (SEPA)": wise("eur_local")[0],
        "Wise EUR SWIFT": wise("eur_swift")[0],
        "Wise USD SWIFT": wise("usd_swift")[0],
    }
    for k, v in sorted(opciones.items(), key=lambda x: -x[1]):
        print(f"  {k:32s} USD {v:.2f}")

    # Verificación: ningún neto puede exceder el bruto
    assert all(v <= BRUTO for v in opciones.values())
    assert all(v > 0 for v in opciones.values())
    print("\nCHECKS: netos <= bruto y > 0 — OK")
    return 0

if __name__ == "__main__":
    sys.exit(main())
