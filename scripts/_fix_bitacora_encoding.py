# -*- coding: utf-8 -*-
"""Repara BITACORA_VIVA.md: convierte bytes cp1252 sueltos a UTF-8 SIN perder datos.
Estrategia: decodificar UTF-8 con surrogateescape (preserva bytes invalidos como surrogatos),
luego cada surrogate se reinterpreta como byte cp1252 y se re-codifica a UTF-8."""
import sys

PATH = r"C:\Users\Usuario\Documents\Proyecto predeterminado\fractal-film\BITACORA_VIVA.md"

data = open(PATH, "rb").read()
before = len(data)

# Paso 1: decodificar UTF-8 preservando bytes invalidos
text = data.decode("utf-8", errors="surrogateescape")

# Paso 2: convertir surrogatos (bytes sueltos, tipicamente cp1252) a caracteres reales
out_chars = []
fixed_bytes = 0
for ch in text:
    cp = ord(ch)
    if 0xDC80 <= cp <= 0xDCFF:
        # Byte solitario: reinterpretarlo como cp1252
        raw = bytes([cp - 0xDC00])
        try:
            out_chars.append(raw.decode("cp1252"))
        except UnicodeDecodeError:
            out_chars.append("?")  # cp1252 tambien tiene huecos (0x81, 0x8D, etc.)
        fixed_bytes += 1
    else:
        out_chars.append(ch)

fixed_text = "".join(out_chars)

# Paso 3: validar que ya es UTF-8 estricto
encoded = fixed_text.encode("utf-8")  # lanzaria error si quedara algo raro

# Paso 4: respaldo + escritura
backup = PATH + ".bak_cp1252"
open(backup, "wb").write(data)
open(PATH, "wb").write(encoded)

# Paso 5: verificacion
check = open(PATH, "rb").read()
check.decode("utf-8")  # debe pasar sin excepcion

print(f"OK: {before} bytes -> {len(check)} bytes")
print(f"Bytes cp1252 reparados: {fixed_bytes}")
print(f"Respaldo: {backup}")
print("BITACORA ahora es UTF-8 valido")
