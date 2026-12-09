"""Fixtures compartidas por los tests."""

from __future__ import annotations

import pytest

from facturas.aplicacion.servicios import ServicioFacturas
from facturas.dominio.clasificacion import ClasificadorReglas
from facturas.infraestructura.repositorio_memoria import RepositorioMemoria


def datos_factura(**cambios) -> dict:
    """Datos validos de una factura; los cambios los sobreescriben."""
    datos = {
        "numero": "F-2026-001",
        "proveedor": "Endesa Energia SA",
        "fecha": "2026-01-15",
        "base": "120.00",
        "tipo_iva": "21",
        "total": "145.20",
        "concepto": "Suministro electrico enero",
    }
    datos.update(cambios)
    return datos


@pytest.fixture
def servicio() -> ServicioFacturas:
    """Servicio con repositorio en memoria y clasificador por defecto."""
    return ServicioFacturas(RepositorioMemoria(), ClasificadorReglas.por_defecto())
