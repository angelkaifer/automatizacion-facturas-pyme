"""Dominio: gasto registrado desde un mensaje (texto, audio o imagen).

Un gasto es un apunte sencillo —fecha, concepto, importe y
categoria— pensado para registrar gastos del dia a dia sin abrir
una factura completa. El canal habitual es un mensaje de texto
("gasto 25,50 comida"); el audio y la imagen no se transcriben ni
se procesan con OCR en este proyecto: quedan como gastos en estado
``pendiente_revision`` para que una persona los revise y complete.
Esa limitacion es deliberada y honesta: no se inventa ningun dato
que no venga en el mensaje.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from enum import Enum

from .extraccion import parsear_importe_europeo
from .validaciones import (
    validar_fecha,
    validar_importe_no_negativo,
    validar_importe_positivo,
    validar_texto,
)


class EstadoGasto(str, Enum):
    """Estado de un gasto registrado desde un mensaje."""

    REGISTRADO = "registrado"
    PENDIENTE_REVISION = "pendiente_revision"


# Palabras clave (subcadena, sin mayusculas) -> categoria.
# Se comprueban en este orden; si ninguna casa, categoria "otros".
_PALABRAS_CATEGORIA: tuple[tuple[str, ...], str] = (
    (("comida", "restaurante", "almuerzo", "cena", "desayuno", "menu", "menú"), "comida"),
    (("taxi", "transporte", "gasolina", "combustible", "autobus", "autobús", "tren"), "transporte"),
    (("luz", "electricidad", "agua", "gas"), "suministros"),
    (("material", "papeleria", "papelería", "oficina", "tornillo"), "material"),
)

_PATRON_FECHA = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
# Importe europeo: miles con punto y coma decimal, coma decimal,
# punto decimal o entero. El orden importa: el patron mas largo primero.
_PATRON_IMPORTE = re.compile(r"\d{1,3}(?:\.\d{3})+,\d{1,2}|\d+,\d{1,2}|\d+\.\d{1,2}|\d+")
_PALABRAS_RUIDO = ("gasto", "factura")


@dataclass(frozen=True)
class Gasto:
    """Un gasto registrado desde un mensaje.

    El importe debe ser mayor que cero, salvo en un gasto pendiente
    de revision (audio o imagen sin datos extraidos), donde es 0,00
    porque el importe real aun no se conoce y no se inventa.
    """

    fecha: date
    concepto: str
    importe: Decimal
    categoria: str = "otros"
    origen: str = "mensaje"
    estado: EstadoGasto = EstadoGasto.REGISTRADO

    def __post_init__(self) -> None:
        object.__setattr__(self, "fecha", validar_fecha(self.fecha, "fecha"))
        object.__setattr__(self, "concepto", validar_texto(self.concepto, "concepto", 500))
        if self.estado is EstadoGasto.PENDIENTE_REVISION:
            object.__setattr__(
                self, "importe", validar_importe_no_negativo(self.importe, "importe")
            )
        else:
            object.__setattr__(self, "importe", validar_importe_positivo(self.importe, "importe"))
        object.__setattr__(self, "categoria", validar_texto(self.categoria, "categoria", 100))
        object.__setattr__(self, "origen", validar_texto(self.origen, "origen", 200))
        if not isinstance(self.estado, EstadoGasto):
            raise TypeError("estado debe ser un EstadoGasto")

    def to_dict(self) -> dict:
        """Representacion serializable, con las cabeceras del CSV."""
        return {
            "fecha": self.fecha.isoformat(),
            "concepto": self.concepto,
            "categoria": self.categoria,
            "importe": str(self.importe),
            "origen": self.origen,
            "estado": self.estado.value,
        }


def clasificar_gasto(concepto: str) -> str:
    """Categoria de un gasto por palabras clave del concepto."""
    texto = concepto.lower()
    for palabras, categoria in _PALABRAS_CATEGORIA:
        if any(palabra in texto for palabra in palabras):
            return categoria
    return "otros"


def extraer_gasto_texto(texto: str, fecha_por_defecto: date | None = None) -> Gasto:
    """Extrae un gasto desde un mensaje de texto.

    Ejemplos: "gasto 25,50 comida", "25.50 € taxi 2026-12-02" o
    "factura 120,00 luz". El importe admite coma o punto decimal
    (y punto de miles con coma decimal, "1.234,56"). La fecha ISO
    es opcional: si no viene en el mensaje se usa la fecha de hoy
    (o ``fecha_por_defecto`` cuando se pasa, util en tests).
    Las palabras "gasto" y "factura" al inicio no forman parte del
    concepto. Sin importe, o con importe cero o negativo, lanza
    ``ValueError``.
    """
    texto_limpio = validar_texto(texto, "texto", 1000)
    fecha = fecha_por_defecto or date.today()
    coincidencia_fecha = _PATRON_FECHA.search(texto_limpio)
    if coincidencia_fecha:
        fecha = validar_fecha(coincidencia_fecha.group(1), "fecha")
        texto_limpio = _PATRON_FECHA.sub(" ", texto_limpio)
    coincidencia_importe = _PATRON_IMPORTE.search(texto_limpio)
    if coincidencia_importe is None:
        raise ValueError(f"no se encontro ningun importe en el mensaje: {texto!r}")
    importe = parsear_importe_europeo(coincidencia_importe.group(0))
    importe = validar_importe_positivo(importe, "importe")
    resto = _PATRON_IMPORTE.sub(" ", texto_limpio, count=1)
    resto = resto.replace("€", " ").replace("$", " ")
    palabras = [
        palabra.strip(".,;:!?()\"'")
        for palabra in resto.split()
        if palabra.strip(".,;:!?()\"'")
        and palabra.lower().strip(".,;:!?()\"'") not in _PALABRAS_RUIDO
    ]
    concepto = " ".join(palabras) or "gasto"
    return Gasto(
        fecha=fecha,
        concepto=concepto,
        importe=importe,
        categoria=clasificar_gasto(concepto),
    )


def gasto_pendiente_revision(tipo: str, remitente: str | None = None) -> Gasto:
    """Gasto pendiente de revision para un audio o una imagen.

    No hay transcripcion ni OCR en este proyecto, asi que no se
    inventa ni concepto ni importe: el importe queda en 0,00 y el
    concepto indica el tipo de mensaje y, si se conoce, el remitente.
    Una persona debe revisarlo y completarlo.
    """
    tipo_limpio = validar_texto(tipo, "tipo", 50).lower()
    if tipo_limpio not in {"audio", "imagen"}:
        raise ValueError(f"tipo debe ser 'audio' o 'imagen', no {tipo!r}")
    concepto = f"{tipo_limpio} pendiente de revisión"
    if remitente:
        concepto += f" ({validar_texto(remitente, 'remitente', 200)})"
    return Gasto(
        fecha=date.today(),
        concepto=concepto,
        importe=Decimal("0.00"),
        categoria="otros",
        origen=tipo_limpio,
        estado=EstadoGasto.PENDIENTE_REVISION,
    )


def con_origen(gasto: Gasto, origen: str) -> Gasto:
    """Copia de ``gasto`` con otro origen (remitente o canal)."""
    return replace(gasto, origen=validar_texto(origen, "origen", 200))


__all__ = [
    "EstadoGasto",
    "Gasto",
    "clasificar_gasto",
    "con_origen",
    "extraer_gasto_texto",
    "gasto_pendiente_revision",
]
