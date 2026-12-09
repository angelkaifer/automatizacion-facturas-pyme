"""Repositorio en memoria (para tests y demos sin base de datos)."""

from __future__ import annotations

from ..dominio.duplicados import huellas_de
from ..dominio.modelos import EstadoFactura, Factura


class RepositorioMemoria:
    """Guarda facturas en una lista; asigna ids secuenciales desde 1."""

    def __init__(self, facturas: list[Factura] | None = None) -> None:
        self._facturas: list[Factura] = list(facturas or [])
        self._siguiente_id = max((f.id or 0 for f in self._facturas), default=0) + 1

    def guardar(self, factura: Factura) -> Factura:
        factura.id = self._siguiente_id
        self._siguiente_id += 1
        self._facturas.append(factura)
        return factura

    def actualizar(self, factura: Factura) -> Factura:
        for indice, guardada in enumerate(self._facturas):
            if guardada.id == factura.id:
                self._facturas[indice] = factura
                return factura
        raise ValueError(f"no existe ninguna factura con id {factura.id}")

    def buscar_por_id(self, factura_id: int) -> Factura | None:
        for factura in self._facturas:
            if factura.id == factura_id:
                return factura
        return None

    def listar(self, estado: EstadoFactura | None = None) -> list[Factura]:
        if estado is None:
            return list(self._facturas)
        return [f for f in self._facturas if f.estado == estado]

    def huellas(self) -> set[str]:
        return huellas_de(self._facturas)
