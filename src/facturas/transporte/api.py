"""API FastAPI minima: bandeja de entrada, ingesta e informe mensual.

Transporte fino: valida la entrada con pydantic, delega en el
servicio y traduce los errores de dominio a codigos HTTP.
"""

from __future__ import annotations

import csv
import io
import tempfile
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from ..aplicacion.servicios import ServicioFacturas
from ..dominio.clasificacion import ClasificadorReglas
from ..dominio.modelos import DuplicadoError, EstadoFactura, Factura, TotalIncoherenteError
from ..infraestructura.ajustes import cargar_ajustes
from ..infraestructura.repositorio_sql import RepositorioSQL


class FacturaEntrada(BaseModel):
    """Cuerpo de una factura nueva en la API."""

    numero: str = Field(min_length=1, max_length=60)
    proveedor: str = Field(min_length=1, max_length=200)
    fecha: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    base: float = Field(gt=0)
    tipo_iva: float
    total: float = Field(gt=0)
    concepto: str = ""
    categoria: str = ""


class FacturaSalida(BaseModel):
    """Factura tal como la devuelve la API."""

    id: int | None
    numero: str
    proveedor: str
    fecha: str
    base: str
    tipo_iva: str
    iva_importe: str
    total: str
    concepto: str
    categoria: str
    estado: str


def _a_salida(factura: Factura) -> FacturaSalida:
    return FacturaSalida(**factura.to_dict())


def crear_app(servicio: ServicioFacturas | None = None) -> FastAPI:
    """Crea la aplicacion; sin servicio, lo construye desde .env."""
    if servicio is None:
        ajustes = cargar_ajustes()
        repositorio = RepositorioSQL(ajustes.database_url)
        reglas = Path(ajustes.reglas)
        clasificador = (
            ClasificadorReglas.desde_json(reglas)
            if reglas.exists()
            else ClasificadorReglas.por_defecto()
        )
        servicio = ServicioFacturas(repositorio, clasificador)

    app = FastAPI(title="Automatizador de facturas para pymes", version="0.1.0")

    @app.get("/salud")
    def salud() -> dict:
        return {"estado": "ok"}

    @app.post("/facturas", response_model=FacturaSalida, status_code=201)
    def crear_factura(entrada: FacturaEntrada) -> FacturaSalida:
        try:
            factura = servicio.ingerir(entrada.model_dump())
        except DuplicadoError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        except (TotalIncoherenteError, ValueError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        return _a_salida(factura)

    @app.get("/facturas", response_model=list[FacturaSalida])
    def listar_facturas(
        estado: EstadoFactura | None = Query(default=None),
    ) -> list[FacturaSalida]:
        return [_a_salida(f) for f in servicio.listar(estado)]

    @app.get("/facturas/{factura_id}", response_model=FacturaSalida)
    def obtener_factura(factura_id: int) -> FacturaSalida:
        factura = servicio._repositorio.buscar_por_id(factura_id)
        if factura is None:
            raise HTTPException(status_code=404, detail=f"no existe factura {factura_id}")
        return _a_salida(factura)

    @app.post("/facturas/{factura_id}/revisar", response_model=FacturaSalida)
    def revisar_factura(factura_id: int) -> FacturaSalida:
        try:
            return _a_salida(servicio.revisar(factura_id))
        except ValueError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error

    @app.get("/informe/{anyo}/{mes}")
    def informe(anyo: int, mes: int) -> dict:
        if not 1 <= mes <= 12:
            raise HTTPException(status_code=422, detail="mes debe estar entre 1 y 12")
        return servicio.informe_mensual(anyo, mes)

    @app.get("/exportar")
    def exportar(estado: EstadoFactura | None = Query(default=EstadoFactura.REVISADO)):
        """Descarga el CSV de facturas y las marca como exportadas."""
        temporal = tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        )
        temporal.close()
        servicio.exportar_csv(temporal.name, estado)
        return FileResponse(temporal.name, media_type="text/csv", filename="facturas.csv")

    @app.get("/exportar/preview")
    def exportar_preview() -> str:
        """CSV en texto plano (util para comprobar la exportacion)."""
        buffer = io.StringIO()
        escritor = csv.DictWriter(buffer, fieldnames=list(FacturaSalida.model_fields))
        escritor.writeheader()
        for factura in servicio.listar():
            escritor.writerow(factura.to_dict())
        return buffer.getvalue()

    return app


app = crear_app()
