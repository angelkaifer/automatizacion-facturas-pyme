"""Extractores de documentos: PDF, CSV, Excel y texto plano.

Cada extractor convierte un fichero en el dict que espera el
servicio de ingesta. El parser de texto vive en el dominio
(``parsear_texto_factura``); aqui solo se lee el fichero.
"""

from __future__ import annotations

import csv
from pathlib import Path

from ..dominio.extraccion import ExtraccionError, parsear_texto_factura


class ExtractorTexto:
    """Extrae una factura desde un fichero de texto plano."""

    def extraer(self, ruta: str) -> dict:
        texto = Path(ruta).read_text(encoding="utf-8")
        return parsear_texto_factura(texto)


class ExtractorPDF:
    """Extrae una factura desde un PDF con texto (pypdf)."""

    def extraer(self, ruta: str) -> dict:
        from pypdf import PdfReader

        lector = PdfReader(ruta)
        texto = "\n".join((pagina.extract_text() or "") for pagina in lector.pages)
        if not texto.strip():
            raise ExtraccionError(f"el PDF {ruta} no contiene texto extraible")
        return parsear_texto_factura(texto)


class ExtractorCSV:
    """Extrae la primera factura de un CSV con cabecera.

    Columnas: numero, proveedor, fecha, base, tipo_iva, total, concepto.
    Para ingerir varias filas, usar ``extraer_todas``.
    """

    COLUMNAS = ("numero", "proveedor", "fecha", "base", "tipo_iva", "total", "concepto")

    def extraer(self, ruta: str) -> dict:
        filas = self.extraer_todas(ruta)
        if not filas:
            raise ExtraccionError(f"el CSV {ruta} no tiene filas de facturas")
        return filas[0]

    def extraer_todas(self, ruta: str) -> list[dict]:
        """Todas las filas del CSV como dicts listos para ingerir."""
        with Path(ruta).open(newline="", encoding="utf-8") as fichero:
            lector = csv.DictReader(fichero)
            if lector.fieldnames is None:
                raise ExtraccionError(f"el CSV {ruta} no tiene cabecera")
            faltan = [c for c in self.COLUMNAS if c not in lector.fieldnames]
            if faltan:
                raise ExtraccionError(f"al CSV {ruta} le faltan columnas: {', '.join(faltan)}")
            return [dict(fila) for fila in lector if any(fila.values())]


class ExtractorExcel:
    """Extrae facturas de un .xlsx con la misma cabecera que el CSV."""

    def extraer(self, ruta: str) -> dict:
        filas = self.extraer_todas(ruta)
        if not filas:
            raise ExtraccionError(f"el Excel {ruta} no tiene filas de facturas")
        return filas[0]

    def extraer_todas(self, ruta: str) -> list[dict]:
        """Todas las filas de la primera hoja como dicts."""
        from openpyxl import load_workbook

        libro = load_workbook(ruta, read_only=True, data_only=True)
        hoja = libro.active
        if hoja is None:
            raise ExtraccionError(f"el Excel {ruta} no tiene hojas")
        filas = list(hoja.iter_rows(values_only=True))
        if not filas:
            raise ExtraccionError(f"el Excel {ruta} esta vacio")
        cabecera = [str(c).strip() if c is not None else "" for c in filas[0]]
        faltan = [c for c in ExtractorCSV.COLUMNAS if c not in cabecera]
        if faltan:
            raise ExtraccionError(f"al Excel {ruta} le faltan columnas: {', '.join(faltan)}")
        resultado = []
        for fila in filas[1:]:
            datos = dict(zip(cabecera, fila))
            if not any(v is not None and str(v).strip() for v in datos.values()):
                continue
            datos["fecha"] = (
                datos["fecha"].isoformat()
                if hasattr(datos["fecha"], "isoformat")
                else str(datos["fecha"])
            )
            resultado.append({k: ("" if v is None else v) for k, v in datos.items()})
        return resultado


def extractor_para(ruta: str) -> ExtractorTexto | ExtractorPDF | ExtractorCSV | ExtractorExcel:
    """Devuelve el extractor adecuado segun la extension del fichero."""
    extension = Path(ruta).suffix.lower()
    if extension == ".pdf":
        return ExtractorPDF()
    if extension == ".csv":
        return ExtractorCSV()
    if extension in {".xlsx", ".xlsm"}:
        return ExtractorExcel()
    if extension == ".txt":
        return ExtractorTexto()
    raise ExtraccionError(f"extension no soportada: {extension} (pdf, csv, xlsx, txt)")
