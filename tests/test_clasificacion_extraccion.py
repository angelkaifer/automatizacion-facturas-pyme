"""Tests de clasificacion por reglas y de extraccion de texto."""

from __future__ import annotations

import pytest

from facturas.dominio.clasificacion import ClasificadorReglas, ReglaClasificacion
from facturas.dominio.extraccion import (
    ExtraccionError,
    parsear_importe_europeo,
    parsear_texto_factura,
)

TEXTO_FACTURA = """FACTURA
Numero: F-2026-001
Proveedor: Endesa Energia SA
Fecha: 2026-01-15
Concepto: Suministro electrico enero
Base: 120.00
IVA: 21
Total: 145.20
"""


def test_clasifica_por_proveedor():
    clasificador = ClasificadorReglas.por_defecto()
    assert clasificador.clasificar("Endesa Energia SA", "cualquier concepto") == "suministros"
    assert clasificador.clasificar("Movistar", "fibra") == "telecomunicaciones"


def test_clasifica_por_concepto():
    clasificador = ClasificadorReglas.por_defecto()
    assert (
        clasificador.clasificar("Proveedor Generico SL", "Alquiler oficina febrero") == "alquiler"
    )
    assert (
        clasificador.clasificar("Proveedor Generico SL", "Ordenador portatil")
        == "equipos informaticos"
    )


def test_gana_la_regla_de_mayor_prioridad():
    reglas = [
        ReglaClasificacion("curso", "formacion", prioridad=10),
        ReglaClasificacion("curso", "software", prioridad=50),
    ]
    assert ClasificadorReglas(reglas).clasificar("Academia X", "Curso de software") == "software"


def test_sin_regla_que_case_queda_sin_clasificar():
    clasificador = ClasificadorReglas.por_defecto()
    assert clasificador.clasificar("Empresa Desconocida SL", "Concepto raro") == "sin clasificar"


def test_reglas_se_cargan_desde_json(tmp_path):
    ruta = tmp_path / "reglas.json"
    ruta.write_text(
        '[{"patron": "taller", "categoria": "mantenimiento", "campo": "concepto", "prioridad": 5}]',
        encoding="utf-8",
    )
    clasificador = ClasificadorReglas.desde_json(ruta)
    assert clasificador.clasificar("Taller Sur", "Revision taller") == "mantenimiento"


def test_parsear_texto_factura_extrae_todos_los_campos():
    datos = parsear_texto_factura(TEXTO_FACTURA)
    assert datos["numero"] == "F-2026-001"
    assert datos["proveedor"] == "Endesa Energia SA"
    assert datos["fecha"] == "2026-01-15"
    assert str(datos["base"]) == "120.00"
    assert str(datos["tipo_iva"]) == "21.00"
    assert str(datos["total"]) == "145.20"


def test_parsear_texto_sin_campos_obligatorios_falla():
    with pytest.raises(ExtraccionError):
        parsear_texto_factura("FACTURA\nProveedor: Nadie\n")


def test_importe_europeo_con_punto_de_miles_y_coma_decimal():
    assert str(parsear_importe_europeo("1.234,56")) == "1234.56"
    assert str(parsear_importe_europeo("120,50")) == "120.50"
    assert str(parsear_importe_europeo("120.50")) == "120.50"
