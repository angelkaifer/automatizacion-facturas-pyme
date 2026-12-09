"""Deteccion de duplicados.

Dos facturas son duplicadas cuando comparten proveedor, numero y
total (huella determinista, ver ``Factura.huella``). La comprobacion
es una funcion pura sobre huellas ya registradas.
"""

from __future__ import annotations

from .modelos import Factura


def es_duplicado(factura: Factura, huellas_existentes: set[str]) -> bool:
    """True si la huella de la factura ya esta registrada."""
    return factura.huella() in huellas_existentes


def huellas_de(facturas: list[Factura]) -> set[str]:
    """Conjunto de huellas de una lista de facturas."""
    return {factura.huella() for factura in facturas}
