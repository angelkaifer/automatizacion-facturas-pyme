"""Dominio del automatizador de facturas."""

from .clasificacion import Clasificador, ClasificadorReglas, ReglaClasificacion
from .duplicados import es_duplicado, huellas_de
from .extraccion import ExtraccionError, parsear_texto_factura
from .gastos import (
    EstadoGasto,
    Gasto,
    clasificar_gasto,
    extraer_gasto_texto,
    gasto_pendiente_revision,
)
from .modelos import (
    DuplicadoError,
    EstadoFactura,
    Factura,
    FacturaError,
    TotalIncoherenteError,
    TransicionEstadoError,
    factura_desde_dict,
)

__all__ = [
    "Clasificador",
    "ClasificadorReglas",
    "ReglaClasificacion",
    "DuplicadoError",
    "EstadoFactura",
    "EstadoGasto",
    "ExtraccionError",
    "Factura",
    "FacturaError",
    "Gasto",
    "TotalIncoherenteError",
    "TransicionEstadoError",
    "clasificar_gasto",
    "es_duplicado",
    "extraer_gasto_texto",
    "factura_desde_dict",
    "gasto_pendiente_revision",
    "huellas_de",
    "parsear_texto_factura",
]
