"""Tests del dominio: factura, IVA, estados y duplicados."""

from __future__ import annotations

from decimal import Decimal

import pytest
from conftest import datos_factura

from facturas.dominio.duplicados import es_duplicado, huellas_de
from facturas.dominio.modelos import (
    EstadoFactura,
    TotalIncoherenteError,
    TransicionEstadoError,
    factura_desde_dict,
)


def test_iva_21_por_ciento_se_calcula_y_cuadra_el_total():
    factura = factura_desde_dict(datos_factura())
    assert factura.iva_importe == Decimal("25.20")
    assert factura.iva_soportado == Decimal("25.20")
    assert factura.base + factura.iva_importe == factura.total


def test_iva_4_por_ciento_en_libros():
    factura = factura_desde_dict(
        datos_factura(
            numero="L-0091",
            proveedor="Libreria Pagina SL",
            base="40.00",
            tipo_iva="4",
            total="41.60",
            concepto="Libros",
        )
    )
    assert factura.iva_importe == Decimal("1.60")


def test_total_incoherente_se_rechaza():
    with pytest.raises(TotalIncoherenteError):
        factura_desde_dict(datos_factura(total="999.99"))


def test_tipo_iva_no_vigente_se_rechaza():
    with pytest.raises(ValueError):
        factura_desde_dict(datos_factura(tipo_iva="18", total="141.60"))


def test_base_no_positiva_se_rechaza():
    with pytest.raises(ValueError):
        factura_desde_dict(datos_factura(base="0", total="0"))


def test_estado_inicial_es_pendiente_y_avanza_a_revisado_y_exportado():
    factura = factura_desde_dict(datos_factura())
    assert factura.estado is EstadoFactura.PENDIENTE
    factura.cambiar_estado(EstadoFactura.REVISADO)
    factura.cambiar_estado(EstadoFactura.EXPORTADO)
    assert factura.estado is EstadoFactura.EXPORTADO


def test_no_se_puede_exportar_una_factura_pendiente():
    factura = factura_desde_dict(datos_factura())
    with pytest.raises(TransicionEstadoError):
        factura.cambiar_estado(EstadoFactura.EXPORTADO)


def test_la_misma_factura_por_dos_canales_tiene_la_misma_huella():
    primera = factura_desde_dict(datos_factura())
    segunda = factura_desde_dict(datos_factura(concepto="Otro concepto"))
    assert primera.huella() == segunda.huella()
    assert es_duplicado(segunda, huellas_de([primera]))


def test_cambiar_el_numero_cambia_la_huella():
    primera = factura_desde_dict(datos_factura())
    segunda = factura_desde_dict(datos_factura(numero="F-2026-002"))
    assert primera.huella() != segunda.huella()
    assert not es_duplicado(segunda, huellas_de([primera]))
