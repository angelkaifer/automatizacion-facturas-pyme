"""Infraestructura: persistencia, extractores y configuracion."""

from .ajustes import Ajustes, cargar_ajustes
from .extractores import (
    ExtractorCSV,
    ExtractorExcel,
    ExtractorPDF,
    ExtractorTexto,
    extractor_para,
)
from .repositorio_memoria import RepositorioMemoria
from .repositorio_sql import RepositorioSQL

__all__ = [
    "Ajustes",
    "ExtractorCSV",
    "ExtractorExcel",
    "ExtractorPDF",
    "ExtractorTexto",
    "RepositorioMemoria",
    "RepositorioSQL",
    "cargar_ajustes",
    "extractor_para",
]
