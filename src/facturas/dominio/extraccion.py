"""Extraccion determinista de datos desde el texto de una factura.

El lector de PDF (pypdf) y de Excel vive en infraestructura; aqui
solo esta el parser de texto plano, puro y testeable sin ficheros.
Formato esperado (el mismo que generan los ejemplos del proyecto):

    FACTURA
    Numero: F-2026-001
    Proveedor: Endesa Energia SA
    Fecha: 2026-01-15
    Concepto: Suministro electrico enero
    Base: 120.00
    IVA: 21
    Total: 145.20
"""

from __future__ import annotations

import re
from decimal import Decimal

from .validaciones import validar_decimal, validar_tipo_iva

_PATRONES = {
    "numero": re.compile(r"n[úu]mero\s*:\s*(.+)", re.IGNORECASE),
    "proveedor": re.compile(r"proveedor\s*:\s*(.+)", re.IGNORECASE),
    "fecha": re.compile(r"fecha\s*:\s*(\d{4}-\d{2}-\d{2})", re.IGNORECASE),
    "concepto": re.compile(r"concepto\s*:\s*(.+)", re.IGNORECASE),
    "base": re.compile(r"base\s*:\s*([\d.,]+)", re.IGNORECASE),
    "tipo_iva": re.compile(r"iva\s*:\s*([\d.,]+)\s*%?", re.IGNORECASE),
    "total": re.compile(r"total\s*:\s*([\d.,]+)", re.IGNORECASE),
}

# Campos sin los cuales una factura no se puede registrar.
_OBLIGATORIOS = ("numero", "proveedor", "fecha", "base", "tipo_iva", "total")


class ExtraccionError(ValueError):
    """El texto no contiene los campos obligatorios de una factura."""


def parsear_texto_factura(texto: str) -> dict:
    """Extrae los campos de una factura desde su texto plano.

    Si falta un campo obligatorio, lanza ExtraccionError indicando
    cuales faltan. No calcula el total: eso lo valida el dominio.
    """
    if not isinstance(texto, str) or not texto.strip():
        raise ExtraccionError("texto vacio: no se puede extraer ninguna factura")
    datos: dict[str, object] = {}
    for campo, patron in _PATRONES.items():
        coincidencia = patron.search(texto)
        if coincidencia:
            datos[campo] = coincidencia.group(1).strip()
    faltan = [campo for campo in _OBLIGATORIOS if campo not in datos]
    if faltan:
        raise ExtraccionError(f"faltan campos obligatorios en la factura: {', '.join(faltan)}")
    datos["base"] = validar_decimal(datos["base"], "base")
    datos["tipo_iva"] = validar_tipo_iva(datos["tipo_iva"])
    datos["total"] = validar_decimal(datos["total"], "total")
    datos["concepto"] = datos.get("concepto", "")
    return datos


def parsear_importe_europeo(texto: str) -> Decimal:
    """Interpreta importes con coma decimal o punto de miles.

    Ejemplos: "1.234,56" -> 1234.56 ; "120,50" -> 120.50 ; "120.50" -> 120.50.
    """
    limpio = texto.strip()
    if "," in limpio and "." in limpio:
        limpio = limpio.replace(".", "").replace(",", ".")
    elif "," in limpio:
        limpio = limpio.replace(",", ".")
    return validar_decimal(limpio, "importe")
