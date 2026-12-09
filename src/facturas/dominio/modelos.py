"""Dominio: factura, estados de la bandeja de entrada y errores propios.

Dominio puro: sin imports de FastAPI, SQLAlchemy ni ninguna
infraestructura. La clasificacion por reglas vive en
``clasificacion.py`` y la deteccion de duplicados en ``duplicados.py``.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum

from .validaciones import (
    validar_decimal,
    validar_fecha,
    validar_importe_no_negativo,
    validar_importe_positivo,
    validar_texto,
    validar_tipo_iva,
)

# Tolerancia en euros al comprobar que base + IVA == total.
TOLERANCIA_TOTAL = Decimal("0.01")


class EstadoFactura(str, Enum):
    """Estado de una factura dentro de la bandeja de entrada."""

    PENDIENTE = "pendiente"
    REVISADO = "revisado"
    EXPORTADO = "exportado"


class FacturaError(ValueError):
    """Error base de las reglas de negocio de facturas."""


class TotalIncoherenteError(FacturaError):
    """La suma base + IVA no coincide con el total declarado."""


class DuplicadoError(FacturaError):
    """Ya existe una factura con el mismo proveedor, numero y total."""


class TransicionEstadoError(FacturaError):
    """Transicion de estado no permitida en la bandeja de entrada."""


# Transiciones permitidas de la bandeja de entrada.
_TRANSICIONES: dict[EstadoFactura, set[EstadoFactura]] = {
    EstadoFactura.PENDIENTE: {EstadoFactura.REVISADO},
    EstadoFactura.REVISADO: {EstadoFactura.EXPORTADO, EstadoFactura.PENDIENTE},
    EstadoFactura.EXPORTADO: set(),
}


@dataclass
class Factura:
    """Una factura de proveedor recibida por la pyme.

    El IVA se calcula a partir de la base y el tipo; si el total
    declarado difiere mas de un centimo, la factura se rechaza.
    """

    numero: str
    proveedor: str
    fecha: date
    base: Decimal
    tipo_iva: Decimal
    total: Decimal
    concepto: str = ""
    categoria: str = "sin clasificar"
    estado: EstadoFactura = EstadoFactura.PENDIENTE
    iva_importe: Decimal = field(init=False)
    id: int | None = None

    def __post_init__(self) -> None:
        self.numero = validar_texto(self.numero, "numero", 60)
        self.proveedor = validar_texto(self.proveedor, "proveedor")
        self.fecha = validar_fecha(self.fecha, "fecha")
        self.base = validar_importe_positivo(self.base, "base")
        self.tipo_iva = validar_tipo_iva(self.tipo_iva)
        self.total = validar_importe_positivo(self.total, "total")
        self.concepto = validar_texto(self.concepto, "concepto", 500) if self.concepto else ""
        self.categoria = validar_texto(self.categoria, "categoria", 100)
        if not isinstance(self.estado, EstadoFactura):
            raise TypeError("estado debe ser un EstadoFactura")
        self.iva_importe = self._calcular_iva()
        if abs((self.base + self.iva_importe) - self.total) > TOLERANCIA_TOTAL:
            raise TotalIncoherenteError(
                f"total {self.total} no coincide con base {self.base} + IVA {self.iva_importe}"
            )

    def _calcular_iva(self) -> Decimal:
        """IVA soportado, redondeado a centimos (redondeo half-up fiscal)."""
        return (self.base * self.tipo_iva / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    @property
    def iva_soportado(self) -> Decimal:
        """Importe de IVA soportado (deducible) de la factura."""
        return self.iva_importe

    def huella(self) -> str:
        """Huella determinista para detectar duplicados exactos.

        Dos facturas con el mismo proveedor, numero y total tienen
        la misma huella aunque lleguen por canales distintos.
        """
        clave = f"{self.proveedor.lower()}|{self.numero.lower()}|{self.total}"
        return hashlib.sha256(clave.encode("utf-8")).hexdigest()

    def cambiar_estado(self, nuevo: EstadoFactura) -> None:
        """Avanza el estado segun las transiciones permitidas."""
        if nuevo not in _TRANSICIONES[self.estado]:
            raise TransicionEstadoError(f"no se puede pasar de {self.estado.value} a {nuevo.value}")
        self.estado = nuevo

    def to_dict(self) -> dict:
        """Representacion serializable de la factura."""
        return {
            "id": self.id,
            "numero": self.numero,
            "proveedor": self.proveedor,
            "fecha": self.fecha.isoformat(),
            "base": str(self.base),
            "tipo_iva": str(self.tipo_iva),
            "iva_importe": str(self.iva_importe),
            "total": str(self.total),
            "concepto": self.concepto,
            "categoria": self.categoria,
            "estado": self.estado.value,
        }


def factura_desde_dict(datos: dict) -> Factura:
    """Reconstruye una Factura desde un diccionario (CSV, JSON o fila BD)."""
    estado = datos.get("estado", EstadoFactura.PENDIENTE)
    if isinstance(estado, str):
        estado = EstadoFactura(estado)
    factura = Factura(
        numero=datos["numero"],
        proveedor=datos["proveedor"],
        fecha=datos["fecha"],
        base=validar_decimal(datos["base"], "base"),
        tipo_iva=validar_tipo_iva(datos["tipo_iva"]),
        total=validar_decimal(datos["total"], "total"),
        concepto=datos.get("concepto", "") or "",
        categoria=datos.get("categoria", "sin clasificar") or "sin clasificar",
        estado=estado,
    )
    factura.id = datos.get("id")
    return factura


# Re-exportados para facilitar los imports desde la aplicacion.
__all__ = [
    "EstadoFactura",
    "Factura",
    "FacturaError",
    "TotalIncoherenteError",
    "DuplicadoError",
    "TransicionEstadoError",
    "factura_desde_dict",
    "validar_importe_no_negativo",
]
