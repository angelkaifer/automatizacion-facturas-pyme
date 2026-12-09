"""Tests del repositorio SQL (SQLite en memoria) y de la API."""

from __future__ import annotations

import pytest
from conftest import datos_factura
from fastapi.testclient import TestClient

from facturas.aplicacion.servicios import ServicioFacturas
from facturas.dominio.clasificacion import ClasificadorReglas
from facturas.dominio.modelos import EstadoFactura
from facturas.infraestructura.repositorio_memoria import RepositorioMemoria
from facturas.infraestructura.repositorio_sql import RepositorioSQL
from facturas.transporte.api import crear_app


def test_repositorio_sql_guarda_y_lista():
    repositorio = RepositorioSQL("sqlite:///:memory:")
    servicio = ServicioFacturas(repositorio, ClasificadorReglas.por_defecto())
    factura = servicio.ingerir(datos_factura())
    assert factura.id == 1
    assert repositorio.buscar_por_id(1).proveedor == "Endesa Energia SA"
    assert len(repositorio.listar()) == 1
    assert len(repositorio.listar(EstadoFactura.PENDIENTE)) == 1
    assert repositorio.listar(EstadoFactura.REVISADO) == []


def test_repositorio_sql_detecta_duplicados_por_huella():
    repositorio = RepositorioSQL("sqlite:///:memory:")
    servicio = ServicioFacturas(repositorio, ClasificadorReglas.por_defecto())
    servicio.ingerir(datos_factura())
    assert len(repositorio.huellas()) == 1
    with pytest.raises(Exception):
        servicio.ingerir(datos_factura())


@pytest.fixture
def cliente():
    servicio = ServicioFacturas(RepositorioMemoria(), ClasificadorReglas.por_defecto())
    return TestClient(crear_app(servicio))


def test_api_crea_factura_y_la_devuelve(cliente):
    respuesta = cliente.post("/facturas", json=datos_factura())
    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["categoria"] == "suministros"
    assert cuerpo["iva_importe"] == "25.20"
    assert cuerpo["estado"] == "pendiente"


def test_api_rechaza_duplicado_con_409(cliente):
    cliente.post("/facturas", json=datos_factura())
    respuesta = cliente.post("/facturas", json=datos_factura())
    assert respuesta.status_code == 409


def test_api_rechaza_total_incoherente_con_422(cliente):
    respuesta = cliente.post("/facturas", json=datos_factura(total="1.00"))
    assert respuesta.status_code == 422


def test_api_lista_revisa_e_informa(cliente):
    cliente.post("/facturas", json=datos_factura())
    assert len(cliente.get("/facturas").json()) == 1
    respuesta = cliente.post("/facturas/1/revisar")
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "revisado"
    informe = cliente.get("/informe/2026/1").json()
    assert informe["n_facturas"] == 1
    assert informe["total_iva_soportado"] == "25.20"
