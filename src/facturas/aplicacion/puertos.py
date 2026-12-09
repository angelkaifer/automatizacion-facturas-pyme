"""Puertos de la aplicacion (interfaces, sin implementacion)."""

from __future__ import annotations

from typing import Protocol

from ..dominio.clasificacion import Clasificador
from ..dominio.modelos import EstadoFactura, Factura


class RepositorioFacturas(Protocol):
    """Puerto de persistencia de facturas."""

    def guardar(self, factura: Factura) -> Factura:
        """Inserta la factura y devuelve la misma con su id asignado."""
        ...

    def actualizar(self, factura: Factura) -> Factura:
        """Actualiza una factura existente (estado, categoria...)."""
        ...

    def buscar_por_id(self, factura_id: int) -> Factura | None:
        """Devuelve la factura con ese id, o None si no existe."""
        ...

    def listar(self, estado: EstadoFactura | None = None) -> list[Factura]:
        """Todas las facturas, opcionalmente filtradas por estado."""
        ...

    def huellas(self) -> set[str]:
        """Huellas de duplicado de todas las facturas guardadas."""
        ...


class ExtractorDocumento(Protocol):
    """Puerto de extraccion: convierte un fichero en datos de factura."""

    def extraer(self, ruta: str) -> dict:
        """Devuelve un dict con los campos de la factura."""
        ...


__all__ = ["Clasificador", "ExtractorDocumento", "RepositorioFacturas"]
