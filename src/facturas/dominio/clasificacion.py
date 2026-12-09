"""Clasificacion de gastos por reglas configurables.

La "IA" de este proyecto es determinista: reglas con prioridad que
casen por proveedor o por palabras del concepto. El clasificador es
un puerto (``Protocol``): manana se puede conectar un LLM externo
implementando el mismo protocolo sin tocar el dominio.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .validaciones import validar_entero, validar_texto


@dataclass(frozen=True)
class ReglaClasificacion:
    """Una regla: si el texto casa, la factura es de esta categoria.

    ``campo`` es "proveedor" o "concepto". A mayor ``prioridad``,
    antes se aplica la regla. La coincidencia es por subcadena
    sin distinguir mayusculas ni tildes simples.
    """

    patron: str
    categoria: str
    campo: str = "concepto"
    prioridad: int = 10

    def __post_init__(self) -> None:
        object.__setattr__(self, "patron", validar_texto(self.patron, "patron", 200))
        object.__setattr__(self, "categoria", validar_texto(self.categoria, "categoria", 100))
        if self.campo not in {"proveedor", "concepto"}:
            raise ValueError(f"campo debe ser 'proveedor' o 'concepto', no {self.campo!r}")
        object.__setattr__(self, "prioridad", validar_entero(self.prioridad, "prioridad"))

    def casa(self, proveedor: str, concepto: str) -> bool:
        """True si el patron aparece en el campo indicado."""
        texto = proveedor if self.campo == "proveedor" else concepto
        return self.patron.lower() in texto.lower()


class Clasificador(Protocol):
    """Puerto de clasificacion: reglas hoy, LLM externo manana."""

    def clasificar(self, proveedor: str, concepto: str) -> str:
        """Devuelve la categoria del gasto."""
        ...


def _normalizar(texto: str) -> str:
    return texto.lower()


class ClasificadorReglas:
    """Clasificador determinista por reglas ordenadas por prioridad."""

    def __init__(self, reglas: list[ReglaClasificacion] | None = None) -> None:
        self._reglas = sorted(reglas or [], key=lambda r: -r.prioridad)

    @property
    def reglas(self) -> tuple[ReglaClasificacion, ...]:
        """Reglas ordenadas por prioridad descendente (copia inmutable)."""
        return tuple(self._reglas)

    def clasificar(self, proveedor: str, concepto: str) -> str:
        """Primera regla que casa; si ninguna casa, "sin clasificar"."""
        for regla in self._reglas:
            if regla.casa(proveedor, concepto):
                return regla.categoria
        return "sin clasificar"

    @classmethod
    def desde_json(cls, ruta: str | Path) -> "ClasificadorReglas":
        """Carga reglas desde un JSON con una lista de objetos regla."""
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        reglas = [ReglaClasificacion(**item) for item in datos]
        return cls(reglas)

    @classmethod
    def por_defecto(cls) -> "ClasificadorReglas":
        """Reglas de ejemplo para una pyme espanola tipica."""
        return cls(
            [
                ReglaClasificacion("endesa", "suministros", campo="proveedor", prioridad=50),
                ReglaClasificacion("iberdrola", "suministros", campo="proveedor", prioridad=50),
                ReglaClasificacion(
                    "movistar", "telecomunicaciones", campo="proveedor", prioridad=50
                ),
                ReglaClasificacion(
                    "vodafone", "telecomunicaciones", campo="proveedor", prioridad=50
                ),
                ReglaClasificacion("orange", "telecomunicaciones", campo="proveedor", prioridad=50),
                ReglaClasificacion("alquiler", "alquiler", prioridad=40),
                ReglaClasificacion("arrendamiento", "alquiler", prioridad=40),
                ReglaClasificacion("papeleria", "material de oficina", prioridad=30),
                ReglaClasificacion("impresora", "material de oficina", prioridad=30),
                ReglaClasificacion("ordenador", "equipos informaticos", prioridad=30),
                ReglaClasificacion("portatil", "equipos informaticos", prioridad=30),
                ReglaClasificacion("software", "software", prioridad=30),
                ReglaClasificacion("licencia", "software", prioridad=30),
                ReglaClasificacion("hosting", "software", prioridad=30),
                ReglaClasificacion("limpieza", "limpieza", prioridad=30),
                ReglaClasificacion("asesoria", "asesoria", prioridad=30),
                ReglaClasificacion("gestoria", "asesoria", prioridad=30),
                ReglaClasificacion("gasolina", "transporte", prioridad=30),
                ReglaClasificacion("combustible", "transporte", prioridad=30),
                ReglaClasificacion("transporte", "transporte", prioridad=20),
                ReglaClasificacion("publicidad", "marketing", prioridad=30),
                ReglaClasificacion("formacion", "formacion", prioridad=30),
                ReglaClasificacion("curso", "formacion", prioridad=30),
            ]
        )
