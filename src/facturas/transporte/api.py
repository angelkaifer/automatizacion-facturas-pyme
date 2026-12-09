"""API FastAPI minima: bandeja de entrada, ingesta e informe mensual.

Transporte fino: valida la entrada con pydantic, delega en el
servicio y traduce los errores de dominio a codigos HTTP.
La interfaz web vive en ``/`` (ver ``transporte.interfaz``).
"""

from __future__ import annotations

import csv
import importlib.util
import io
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from ..aplicacion.servicios import ServicioFacturas
from ..dominio.clasificacion import ClasificadorReglas
from ..dominio.extraccion import ExtraccionError
from ..dominio.gastos import Gasto
from ..dominio.modelos import DuplicadoError, EstadoFactura, Factura, TotalIncoherenteError
from ..infraestructura.ajustes import cargar_ajustes
from ..infraestructura.extractores import ExtractorCSV, ExtractorExcel, extractor_para
from ..infraestructura.repositorio_sql import RepositorioSQL
from .interfaz import PAGINA_HTML

# Raiz del proyecto (src/facturas/transporte/api.py -> 3 niveles).
RAIZ = Path(__file__).resolve().parents[3]
EJEMPLOS_CSV = RAIZ / "examples" / "facturas_ejemplo.csv"
GENERADOR_EJEMPLOS = RAIZ / "scripts" / "generar_ejemplos.py"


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


class GastoEntrada(BaseModel):
    """Cuerpo de un gasto registrado por mensaje."""

    texto: str = Field(min_length=1, max_length=1000)
    remitente: str = ""
    tipo: str = "texto"


class GastoSalida(BaseModel):
    """Gasto tal como lo devuelve la API."""

    fecha: str
    concepto: str
    categoria: str
    importe: str
    origen: str
    estado: str


def _a_salida(factura: Factura) -> FacturaSalida:
    return FacturaSalida(**factura.to_dict())


def _gasto_a_salida(gasto: Gasto) -> GastoSalida:
    return GastoSalida(**gasto.to_dict())


def _ingestar_fichero(servicio: ServicioFacturas, ruta: str, nombre: str) -> dict:
    """Ingiere un fichero y resume el resultado.

    Los CSV y Excel pueden traer varias facturas: se ingiere fila a
    fila, se cuentan las duplicadas y se recogen los errores sin
    abortar el resto. Un PDF o TXT trae una sola factura.
    """
    try:
        extractor = extractor_para(ruta)
    except ExtraccionError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    ingeridas = 0
    duplicadas = 0
    errores: list[str] = []
    if isinstance(extractor, (ExtractorCSV, ExtractorExcel)):
        try:
            filas = extractor.extraer_todas(ruta)
        except ExtraccionError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        for datos in filas:
            try:
                servicio.ingerir(datos)
                ingeridas += 1
            except DuplicadoError:
                duplicadas += 1
            except (ValueError, TypeError) as error:
                errores.append(f"{datos.get('numero', '?')}: {error}")
    else:
        try:
            servicio.ingerir_documento(ruta, extractor)
            ingeridas = 1
        except DuplicadoError:
            duplicadas = 1
        except (ValueError, TypeError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
    return {
        "fichero": nombre,
        "ingeridas": ingeridas,
        "duplicadas": duplicadas,
        "errores": errores,
    }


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

    @app.get("/", response_class=HTMLResponse)
    def interfaz() -> str:
        """Interfaz web: bandeja, ingesta, informe y gastos."""
        return PAGINA_HTML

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

    @app.post("/facturas/archivo")
    async def subir_facturas(archivo: UploadFile = File(...)) -> dict:
        """Ingiere un fichero subido (PDF, CSV, Excel o TXT)."""
        sufijo = Path(archivo.filename or "").suffix
        with tempfile.NamedTemporaryFile(suffix=sufijo, delete=False) as temporal:
            temporal.write(await archivo.read())
            ruta = temporal.name
        try:
            return _ingestar_fichero(servicio, ruta, archivo.filename or "fichero")
        finally:
            Path(ruta).unlink(missing_ok=True)

    @app.post("/ejemplos/ingerir")
    def ingerir_ejemplos() -> dict:
        """Ingiere el CSV de ejemplo (10 facturas inventadas)."""
        if not EJEMPLOS_CSV.exists():
            raise HTTPException(status_code=404, detail="no hay fichero de ejemplos en este equipo")
        return _ingestar_fichero(servicio, str(EJEMPLOS_CSV), EJEMPLOS_CSV.name)

    @app.post("/ejemplos/regenerar")
    def regenerar_ejemplos() -> dict:
        """Regenera los PDF y el Excel de ejemplo desde el CSV.

        Los PDF y XLSX no se versionan (son binarios); se generan
        con ``scripts/generar_ejemplos.py`` a partir del CSV.
        """
        if not GENERADOR_EJEMPLOS.exists():
            raise HTTPException(status_code=404, detail="no existe scripts/generar_ejemplos.py")
        if not EJEMPLOS_CSV.exists():
            raise HTTPException(status_code=404, detail="falta examples/facturas_ejemplo.csv")
        especificacion = importlib.util.spec_from_file_location(
            "generar_ejemplos", GENERADOR_EJEMPLOS
        )
        if especificacion is None or especificacion.loader is None:
            raise HTTPException(
                status_code=500, detail="no se pudo cargar scripts/generar_ejemplos.py"
            )
        modulo = importlib.util.module_from_spec(especificacion)
        especificacion.loader.exec_module(modulo)
        modulo.main()
        generados = sorted(p.name for p in (RAIZ / "examples").glob("factura_ejemplo_*.pdf"))
        generados.append("facturas_ejemplo.xlsx")
        return {"generados": generados}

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

    @app.post("/gastos", response_model=GastoSalida, status_code=201)
    def registrar_gasto(entrada: GastoEntrada) -> GastoSalida:
        """Registra un gasto desde un mensaje de texto.

        Los gastos por mensaje viven solo en memoria: se pierden al
        reiniciar el servidor si antes no se exportan a CSV.
        """
        mensaje: dict = {"tipo": entrada.tipo, "texto": entrada.texto}
        if entrada.remitente:
            mensaje["remitente"] = entrada.remitente
        try:
            return _gasto_a_salida(servicio.registrar_gasto_mensaje(mensaje))
        except (ValueError, TypeError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    @app.get("/gastos", response_model=list[GastoSalida])
    def listar_gastos() -> list[GastoSalida]:
        return [_gasto_a_salida(g) for g in servicio.listar_gastos()]

    @app.get("/gastos/informe/{anyo}/{mes}")
    def informe_gastos(anyo: int, mes: int) -> dict:
        if not 1 <= mes <= 12:
            raise HTTPException(status_code=422, detail="mes debe estar entre 1 y 12")
        return servicio.informe_gastos_mensual(anyo, mes)

    @app.get("/gastos/exportar")
    def exportar_gastos():
        """Descarga el CSV con todos los gastos por mensaje."""
        temporal = tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        )
        temporal.close()
        servicio.exportar_gastos_csv(temporal.name)
        return FileResponse(temporal.name, media_type="text/csv", filename="gastos.csv")

    return app


app = crear_app()
