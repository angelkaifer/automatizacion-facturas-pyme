"""Tests de gastos por mensaje: parseo, categorias, pendientes e informe."""

from __future__ import annotations

import csv
from datetime import date

import pytest

from facturas.dominio.gastos import (
    EstadoGasto,
    extraer_gasto_texto,
    gasto_pendiente_revision,
)


def test_parseo_con_coma_decimal_y_categoria_comida():
    gasto = extraer_gasto_texto("gasto 25,50 comida", fecha_por_defecto=date(2026, 12, 2))
    assert str(gasto.importe) == "25.50"
    assert gasto.concepto == "comida"
    assert gasto.categoria == "comida"
    assert gasto.fecha == date(2026, 12, 2)
    assert gasto.estado is EstadoGasto.REGISTRADO


def test_parseo_con_punto_decimal_fecha_iso_y_categoria_transporte():
    gasto = extraer_gasto_texto("25.50 € taxi 2026-12-02")
    assert str(gasto.importe) == "25.50"
    assert gasto.concepto == "taxi"
    assert gasto.categoria == "transporte"
    assert gasto.fecha == date(2026, 12, 2)


def test_fecha_opcional_usa_la_fecha_de_hoy():
    gasto = extraer_gasto_texto("factura 120,00 luz")
    assert gasto.fecha == date.today()
    assert str(gasto.importe) == "120.00"
    assert gasto.categoria == "suministros"


def test_categoria_por_palabra_clave_y_otros_sin_palabra_conocida():
    assert extraer_gasto_texto("gasto 15,00 material oficina").categoria == "material"
    assert extraer_gasto_texto("gasto 10,00 flores").categoria == "otros"


def test_importe_cero_o_sin_importe_se_rechaza(servicio):
    with pytest.raises(ValueError):
        extraer_gasto_texto("gasto 0,00 comida")
    with pytest.raises(ValueError):
        extraer_gasto_texto("gasto comida sin importe")
    with pytest.raises(ValueError):
        servicio.registrar_gasto_mensaje({"tipo": "texto", "texto": "gasto comida"})
    assert servicio.listar_gastos() == []


def test_audio_queda_pendiente_de_revision_sin_inventar_datos(servicio):
    gasto = servicio.registrar_gasto_mensaje({"tipo": "audio", "texto": "", "remitente": "Maria"})
    assert gasto.estado is EstadoGasto.PENDIENTE_REVISION
    assert str(gasto.importe) == "0.00"
    assert "audio" in gasto.concepto
    assert "Maria" in gasto.concepto
    assert gasto_pendiente_revision("imagen").estado is EstadoGasto.PENDIENTE_REVISION


def test_registrar_gasto_por_mensaje_de_texto(servicio):
    gasto = servicio.registrar_gasto_mensaje(
        {"tipo": "texto", "texto": "gasto 25,50 comida", "remitente": "Maria"}
    )
    assert gasto.origen == "Maria"
    assert gasto.categoria == "comida"
    assert len(servicio.listar_gastos()) == 1


def test_informe_gastos_mensual_por_categoria_sin_contar_pendientes(servicio):
    servicio.registrar_gasto_mensaje({"tipo": "texto", "texto": "gasto 25,50 comida 2026-12-02"})
    servicio.registrar_gasto_mensaje({"tipo": "texto", "texto": "gasto 10,00 comida 2026-12-03"})
    servicio.registrar_gasto_mensaje({"tipo": "texto", "texto": "25.50 € taxi 2026-12-02"})
    servicio.registrar_gasto_mensaje({"tipo": "audio", "texto": ""})
    informe = servicio.informe_gastos_mensual(2026, 12)
    assert informe["n_gastos"] == 3
    assert informe["total_general"] == "61.00"
    assert informe["por_categoria"]["comida"] == {"n": 2, "total": "35.50"}
    assert informe["por_categoria"]["transporte"] == {"n": 1, "total": "25.50"}
    assert informe["pendientes_revision"] == 1


def test_exportar_gastos_csv_con_cabeceras_de_hoja_de_calculo(servicio, tmp_path):
    servicio.registrar_gasto_mensaje({"tipo": "texto", "texto": "gasto 25,50 comida 2026-12-02"})
    servicio.registrar_gasto_mensaje({"tipo": "audio", "texto": ""})
    destino = tmp_path / "gastos.csv"
    assert servicio.exportar_gastos_csv(destino) == 2
    with destino.open(encoding="utf-8") as fichero:
        lector = csv.DictReader(fichero)
        assert lector.fieldnames == [
            "fecha",
            "concepto",
            "categoria",
            "importe",
            "origen",
            "estado",
        ]
        filas = list(lector)
    assert filas[0]["concepto"] == "comida"
    assert filas[0]["importe"] == "25.50"
    assert filas[0]["estado"] == "registrado"
    assert filas[1]["estado"] == "pendiente_revision"
    assert filas[1]["importe"] == "0.00"
