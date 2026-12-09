"""CLI del automatizador de facturas.

Uso:
    facturas ingestar examples/facturas_ejemplo.csv
    facturas ingestar examples/factura_ejemplo_1.pdf
    facturas listar [--estado pendiente|revisado|exportado]
    facturas revisar 1
    facturas exportar salida/facturas.csv
    facturas informe 2026-01
    facturas servir [--puerto 8101]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ..aplicacion.servicios import ServicioFacturas
from ..dominio.clasificacion import ClasificadorReglas
from ..dominio.modelos import DuplicadoError, EstadoFactura, FacturaError
from ..infraestructura.ajustes import cargar_ajustes
from ..infraestructura.extractores import ExtractorCSV, ExtractorExcel, extractor_para
from ..infraestructura.repositorio_sql import RepositorioSQL


def _crear_servicio(ruta_db: str | None) -> ServicioFacturas:
    ajustes = cargar_ajustes()
    url = ruta_db or ajustes.database_url
    repositorio = RepositorioSQL(url)
    reglas = Path(ajustes.reglas)
    clasificador = (
        ClasificadorReglas.desde_json(reglas)
        if reglas.exists()
        else ClasificadorReglas.por_defecto()
    )
    return ServicioFacturas(repositorio, clasificador)


def _resumen(factura) -> str:
    """Una linea legible con lo esencial de una factura ingerida."""
    return (
        f"ingestada {factura.id}: {factura.proveedor} {factura.numero} "
        f"{factura.total} EUR [{factura.categoria}]"
    )


def _ingestar(servicio: ServicioFacturas, ruta: str) -> int:
    """Ingiere un fichero; devuelve cuantas facturas se registraron."""
    extractor = extractor_para(ruta)
    if isinstance(extractor, (ExtractorCSV, ExtractorExcel)):
        guardadas = 0
        for datos in extractor.extraer_todas(ruta):
            try:
                factura = servicio.ingerir(datos)
            except DuplicadoError as error:
                print(f"duplicado, se omite: {error}")
                continue
            print(_resumen(factura))
            guardadas += 1
        return guardadas
    factura = servicio.ingerir_documento(ruta, extractor)
    print(_resumen(factura))
    return 1


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada de la CLI; devuelve el codigo de salida."""
    parser = argparse.ArgumentParser(
        prog="facturas", description="Automatizador de facturas para pymes"
    )
    parser.add_argument("--db", default=None, help="URL de base de datos (por defecto, .env)")
    sub = parser.add_subparsers(dest="comando", required=True)

    p_ingestar = sub.add_parser("ingestar", help="Ingiere un PDF, CSV, Excel o TXT")
    p_ingestar.add_argument("fichero")

    p_listar = sub.add_parser("listar", help="Muestra la bandeja de entrada")
    p_listar.add_argument("--estado", choices=[e.value for e in EstadoFactura], default=None)

    p_revisar = sub.add_parser("revisar", help="Marca una factura como revisada")
    p_revisar.add_argument("id", type=int)

    p_exportar = sub.add_parser("exportar", help="Exporta facturas revisadas a CSV")
    p_exportar.add_argument("destino")
    p_exportar.add_argument(
        "--estado", choices=[e.value for e in EstadoFactura], default="revisado"
    )

    p_informe = sub.add_parser("informe", help="Informe mensual, formato YYYY-MM")
    p_informe.add_argument("mes")

    p_servir = sub.add_parser("servir", help="Arranca la API FastAPI")
    p_servir.add_argument("--puerto", type=int, default=None)

    args = parser.parse_args(argv)
    try:
        servicio = _crear_servicio(args.db)
        if args.comando == "ingestar":
            total = _ingestar(servicio, args.fichero)
            print(f"{total} factura(s) ingestada(s)")
        elif args.comando == "listar":
            estado = EstadoFactura(args.estado) if args.estado else None
            for factura in servicio.listar(estado):
                print(
                    f"{factura.id:>3} [{factura.estado.value:<9}] {factura.fecha} "
                    f"{factura.proveedor:<28} {factura.numero:<14} {factura.total:>9} EUR "
                    f"[{factura.categoria}]"
                )
        elif args.comando == "revisar":
            factura = servicio.revisar(args.id)
            print(f"factura {factura.id} revisada")
        elif args.comando == "exportar":
            estado = EstadoFactura(args.estado)
            filas = servicio.exportar_csv(args.destino, estado)
            print(f"{filas} factura(s) exportadas a {args.destino}")
        elif args.comando == "informe":
            anyo, mes = (int(parte) for parte in args.mes.split("-"))
            informe = servicio.informe_mensual(anyo, mes)
            print(
                f"Informe {anyo}-{mes:02d}: {informe['n_facturas']} facturas, "
                f"base {informe['total_base']} EUR, "
                f"IVA soportado {informe['total_iva_soportado']} EUR, "
                f"total {informe['total']} EUR, pendientes {informe['pendientes']}"
            )
            for categoria, valores in informe["por_categoria"].items():
                print(f"  {categoria:<25} {valores['n']:>2} fact.  total {valores['total']:>9} EUR")
            print("  Top proveedores:")
            for proveedor, veces in informe["top_proveedores"]:
                print(f"    {proveedor}: {veces}")
        elif args.comando == "servir":
            import uvicorn

            ajustes = cargar_ajustes()
            puerto = args.puerto or ajustes.puerto
            print(f"API en http://127.0.0.1:{puerto} (docs en /docs)")
            uvicorn.run("facturas.transporte.api:app", host="127.0.0.1", port=puerto)
    except (FacturaError, ValueError, FileNotFoundError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
