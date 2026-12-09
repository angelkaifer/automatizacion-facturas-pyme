"""Tests del servicio: ingesta, duplicados, bandeja, exportacion e informe."""

from __future__ import annotations

import csv

import pytest
from conftest import datos_factura

from facturas.dominio.modelos import DuplicadoError, EstadoFactura


def test_ingerir_clasifica_por_reglas(servicio):
    factura = servicio.ingerir(datos_factura())
    assert factura.categoria == "suministros"
    assert factura.estado is EstadoFactura.PENDIENTE
    assert factura.id == 1


def test_ingerir_un_duplicado_lanza_error(servicio):
    servicio.ingerir(datos_factura())
    with pytest.raises(DuplicadoError):
        servicio.ingerir(datos_factura())


def test_ingerir_respeta_la_categoria_explicita(servicio):
    factura = servicio.ingerir(datos_factura(categoria="gastos varios"))
    assert factura.categoria == "gastos varios"


def test_revisar_cambia_el_estado_y_listar_filtra(servicio):
    factura = servicio.ingerir(datos_factura())
    servicio.revisar(factura.id)
    assert servicio.listar(EstadoFactura.REVISADO)[0].id == factura.id
    assert servicio.listar(EstadoFactura.PENDIENTE) == []


def test_revisar_una_factura_inexistente_falla(servicio):
    with pytest.raises(ValueError):
        servicio.revisar(999)


def test_exportar_csv_marca_las_revisadas_como_exportadas(servicio, tmp_path):
    primera = servicio.ingerir(datos_factura())
    servicio.ingerir(
        datos_factura(
            numero="F-2026-002", proveedor="Movistar", base="45.00", total="54.45", concepto="Fibra"
        )
    )
    servicio.revisar(primera.id)
    destino = tmp_path / "facturas.csv"
    filas = servicio.exportar_csv(destino, EstadoFactura.REVISADO)
    assert filas == 1
    with destino.open(encoding="utf-8") as fichero:
        contenido = list(csv.DictReader(fichero))
    assert len(contenido) == 1
    assert contenido[0]["numero"] == "F-2026-001"
    assert contenido[0]["categoria"] == "suministros"
    assert servicio.listar(EstadoFactura.EXPORTADO)[0].id == primera.id


def test_informe_mensual_suma_base_iva_y_total_por_categoria(servicio):
    servicio.ingerir(datos_factura())
    servicio.ingerir(
        datos_factura(
            numero="F-2026-002", proveedor="Movistar", base="45.00", total="54.45", concepto="Fibra"
        )
    )
    servicio.ingerir(
        datos_factura(
            numero="F-2026-003",
            proveedor="Iberdrola",
            fecha="2026-02-05",
            base="110.00",
            total="133.10",
            concepto="Suministro febrero",
        )
    )
    informe = servicio.informe_mensual(2026, 1)
    assert informe["n_facturas"] == 2
    assert informe["total_base"] == "165.00"
    assert informe["total_iva_soportado"] == "34.65"
    assert informe["total"] == "199.65"
    assert informe["por_categoria"]["suministros"]["n"] == 1
    assert informe["por_categoria"]["telecomunicaciones"]["total"] == "54.45"
    assert informe["top_proveedores"][0][0] in {"Endesa Energia SA", "Movistar"}
    assert informe["pendientes"] == 2


def test_informe_de_un_mes_sin_facturas_es_cero(servicio):
    informe = servicio.informe_mensual(2026, 3)
    assert informe["n_facturas"] == 0
    assert informe["total"] == "0"
    assert informe["por_categoria"] == {}
