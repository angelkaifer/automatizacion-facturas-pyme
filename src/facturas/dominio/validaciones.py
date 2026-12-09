"""Validaciones centralizadas.

Toda validacion de tipos y rangos vive aqui, una sola vez.
Las propiedades del dominio delegan en estas funciones.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation


def _is_str(valor: object, campo: str) -> str:
    """Devuelve ``valor`` como texto no vacio o lanza TypeError/ValueError."""
    if not isinstance(valor, str):
        raise TypeError(f"{campo} debe ser texto, no {type(valor).__name__}")
    texto = valor.strip()
    if not texto:
        raise ValueError(f"{campo} no puede estar vacio")
    return texto


def validar_texto(valor: object, campo: str, max_longitud: int = 200) -> str:
    """Valida un texto no vacio con longitud maxima."""
    texto = _is_str(valor, campo)
    if len(texto) > max_longitud:
        raise ValueError(f"{campo} supera los {max_longitud} caracteres")
    return texto


def validar_decimal(valor: object, campo: str) -> Decimal:
    """Valida un importe y lo devuelve como Decimal con 2 decimales."""
    if isinstance(valor, bool):
        raise TypeError(f"{campo} debe ser un numero, no booleano")
    if isinstance(valor, Decimal):
        numero = valor
    elif isinstance(valor, (int, float)):
        numero = Decimal(str(valor))
    elif isinstance(valor, str):
        texto = valor.strip().replace(",", ".")
        try:
            numero = Decimal(texto)
        except InvalidOperation:
            raise ValueError(f"{campo} no es un importe valido: {valor!r}") from None
    else:
        raise TypeError(f"{campo} debe ser un numero, no {type(valor).__name__}")
    return numero.quantize(Decimal("0.01"))


def validar_importe_positivo(valor: object, campo: str) -> Decimal:
    """Valida un importe mayor que cero."""
    numero = validar_decimal(valor, campo)
    if numero <= 0:
        raise ValueError(f"{campo} debe ser mayor que cero, no {numero}")
    return numero


def validar_importe_no_negativo(valor: object, campo: str) -> Decimal:
    """Valida un importe mayor o igual que cero."""
    numero = validar_decimal(valor, campo)
    if numero < 0:
        raise ValueError(f"{campo} no puede ser negativo, no {numero}")
    return numero


def validar_tipo_iva(valor: object, campo: str = "tipo_iva") -> Decimal:
    """Valida que el tipo de IVA sea uno de los tipos vigentes en Espana."""
    numero = validar_decimal(valor, campo)
    permitidos = {Decimal("0"), Decimal("4"), Decimal("10"), Decimal("21")}
    if numero not in permitidos:
        raise ValueError(f"{campo} debe ser uno de {sorted(permitidos)}, no {numero}")
    return numero


def validar_fecha(valor: object, campo: str) -> date:
    """Valida una fecha (date o texto ISO YYYY-MM-DD)."""
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str):
        try:
            return date.fromisoformat(valor.strip())
        except ValueError:
            raise ValueError(f"{campo} debe ser una fecha ISO YYYY-MM-DD, no {valor!r}") from None
    raise TypeError(f"{campo} debe ser una fecha, no {type(valor).__name__}")


def validar_entero(valor: object, campo: str, minimo: int | None = None) -> int:
    """Valida un entero, opcionalmente con minimo."""
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise TypeError(f"{campo} debe ser un entero, no {type(valor).__name__}")
    if minimo is not None and valor < minimo:
        raise ValueError(f"{campo} debe ser mayor o igual que {minimo}, no {valor}")
    return valor
