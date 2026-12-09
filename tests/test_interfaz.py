"""Tests de la interfaz web y de los endpoints nuevos (subida,
ejemplos y gastos por mensaje)."""

from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient

from facturas.aplicacion.servicios import ServicioFacturas
from facturas.dominio.clasificacion import ClasificadorReglas
from facturas.infraestructura.repositorio_memoria import RepositorioMemoria
from facturas.transporte.api import RAIZ, crear_app

EJEMPLOS = RAIZ / "examples"


@pytest.fixture
def cliente():
    servicio = ServicioFacturas(RepositorioMemoria(), ClasificadorReglas.por_defecto())
    return TestClient(crear_app(servicio))


def test_interfaz_en_raiz_devuelve_html(cliente):
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "text/html" in respuesta.headers["content-type"]
    assert "Bandeja de entrada" in respuesta.text
    assert "Ingerir las 10 facturas de ejemplo" in respuesta.text
    assert "Gasto por mensaje" in respuesta.text
    assert "Informe mensual" in respuesta.text


def test_interfaz_redisenada_libro_de_facturas(cliente):
    """Rediseño gestoría: membrete, pasos, cifras del mes y sellos."""
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    texto = respuesta.text
    assert "Libro de facturas" in texto
    assert "Ingiere las facturas" in texto
    assert "Revisa las pendientes" in texto
    assert "kpi-total" in texto
    assert "kpi-iva" in texto
    assert 'class="estado ' in texto
    assert "sello" in texto


def test_salud_sigue_ok(cliente):
    assert cliente.get("/salud").json() == {"estado": "ok"}


def test_ingerir_ejemplos_diez_y_segunda_vez_duplicadas(cliente):
    primera = cliente.post("/ejemplos/ingerir")
    assert primera.status_code == 200
    assert primera.json()["ingeridas"] == 10
    assert primera.json()["duplicadas"] == 0
    assert primera.json()["errores"] == []
    assert len(cliente.get("/facturas").json()) == 10
    segunda = cliente.post("/ejemplos/ingerir")
    assert segunda.json()["ingeridas"] == 0
    assert segunda.json()["duplicadas"] == 10


def test_regenerar_ejemplos_genera_pdf_y_excel(cliente):
    respuesta = cliente.post("/ejemplos/regenerar")
    assert respuesta.status_code == 200
    generados = respuesta.json()["generados"]
    assert "facturas_ejemplo.xlsx" in generados
    assert len([g for g in generados if g.endswith(".pdf")]) == 3
    assert (EJEMPLOS / "facturas_ejemplo.xlsx").exists()


def test_subir_csv_por_api_ingiere_diez(cliente):
    with (EJEMPLOS / "facturas_ejemplo.csv").open("rb") as fichero:
        respuesta = cliente.post(
            "/facturas/archivo",
            files={"archivo": ("facturas_ejemplo.csv", fichero, "text/csv")},
        )
    assert respuesta.status_code == 200
    assert respuesta.json()["ingeridas"] == 10
    assert len(cliente.get("/facturas").json()) == 10


def test_subir_pdf_por_api_ingiere_una(cliente):
    with (EJEMPLOS / "factura_ejemplo_1.pdf").open("rb") as fichero:
        respuesta = cliente.post(
            "/facturas/archivo",
            files={"archivo": ("factura_ejemplo_1.pdf", fichero, "application/pdf")},
        )
    assert respuesta.status_code == 200
    assert respuesta.json()["ingeridas"] == 1
    assert respuesta.json()["duplicadas"] == 0


def test_subir_extension_no_soportada_da_422(cliente):
    respuesta = cliente.post(
        "/facturas/archivo",
        files={"archivo": ("foto.png", b"no es una factura", "image/png")},
    )
    assert respuesta.status_code == 422


def test_gastos_por_api_registrar_listar_e_informe(cliente):
    respuesta = cliente.post("/gastos", json={"texto": "gasto 25,50 comida", "remitente": "Maria"})
    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["concepto"] == "comida"
    assert cuerpo["importe"] == "25.50"
    assert cuerpo["categoria"] == "comida"
    assert cuerpo["origen"] == "Maria"
    assert cuerpo["estado"] == "registrado"
    assert len(cliente.get("/gastos").json()) == 1
    hoy = date.today()
    informe = cliente.get(f"/gastos/informe/{hoy.year}/{hoy.month}").json()
    assert informe["n_gastos"] == 1
    assert informe["total_general"] == "25.50"
    exportar = cliente.get("/gastos/exportar")
    assert exportar.status_code == 200
    assert "text/csv" in exportar.headers["content-type"]
    assert "comida" in exportar.text


def test_gastos_sin_importe_da_422_y_no_registra(cliente):
    respuesta = cliente.post("/gastos", json={"texto": "gasto comida"})
    assert respuesta.status_code == 422
    assert cliente.get("/gastos").json() == []
