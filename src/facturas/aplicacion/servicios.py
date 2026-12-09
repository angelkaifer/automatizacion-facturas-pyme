"""Casos de uso: ingesta, revision, exportacion e informe mensual."""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from ..dominio.clasificacion import Clasificador
from ..dominio.duplicados import es_duplicado
from ..dominio.gastos import (
    EstadoGasto,
    Gasto,
    con_origen,
    extraer_gasto_texto,
    gasto_pendiente_revision,
)
from ..dominio.modelos import (
    DuplicadoError,
    EstadoFactura,
    Factura,
    factura_desde_dict,
)
from .puertos import ExtractorDocumento, RepositorioFacturas


class ServicioFacturas:
    """Orquesta los casos de uso sobre el repositorio y el clasificador."""

    def __init__(self, repositorio: RepositorioFacturas, clasificador: Clasificador) -> None:
        self._repositorio = repositorio
        self._clasificador = clasificador
        # Los gastos por mensaje viven solo en memoria en esta version:
        # no hay tabla de gastos en el repositorio SQL. Se pierden al
        # reiniciar, salvo que se exporten antes a CSV.
        self._gastos: list[Gasto] = []

    def ingerir(self, datos: dict) -> Factura:
        """Registra una factura: clasifica, valida y rechaza duplicados.

        La categoria se calcula con el clasificador salvo que los
        datos ya traigan una categoria explicita no vacia.
        """
        categoria = datos.get("categoria") or self._clasificador.clasificar(
            str(datos.get("proveedor", "")), str(datos.get("concepto", ""))
        )
        factura = factura_desde_dict({**datos, "categoria": categoria})
        if es_duplicado(factura, self._repositorio.huellas()):
            raise DuplicadoError(
                f"duplicado: {factura.proveedor} {factura.numero} total {factura.total}"
            )
        return self._repositorio.guardar(factura)

    def ingerir_documento(self, ruta: str, extractor: ExtractorDocumento) -> Factura:
        """Ingiere un fichero (PDF, CSV o Excel) usando su extractor."""
        return self.ingerir(extractor.extraer(ruta))

    def listar(self, estado: EstadoFactura | None = None) -> list[Factura]:
        """Bandeja de entrada, opcionalmente filtrada por estado."""
        return self._repositorio.listar(estado)

    def revisar(self, factura_id: int) -> Factura:
        """Marca una factura pendiente como revisada."""
        factura = self._obtener(factura_id)
        factura.cambiar_estado(EstadoFactura.REVISADO)
        return self._repositorio.actualizar(factura)

    def _obtener(self, factura_id: int) -> Factura:
        factura = self._repositorio.buscar_por_id(factura_id)
        if factura is None:
            raise ValueError(f"no existe ninguna factura con id {factura_id}")
        return factura

    def exportar_csv(self, destino: str | Path, estado: EstadoFactura | None = None) -> int:
        """Exporta facturas a CSV y las marca como exportadas.

        Solo se exportan facturas revisadas (o todas si no se filtra
        estado y se pasa explicitamente). Devuelve el numero de filas.
        Las facturas exportadas pasan a estado EXPORTADO.
        """
        facturas = self._repositorio.listar(estado)
        campos = [
            "id",
            "numero",
            "proveedor",
            "fecha",
            "base",
            "tipo_iva",
            "iva_importe",
            "total",
            "concepto",
            "categoria",
            "estado",
        ]
        with Path(destino).open("w", newline="", encoding="utf-8") as fichero:
            escritor = csv.DictWriter(fichero, fieldnames=campos)
            escritor.writeheader()
            for factura in facturas:
                escritor.writerow(factura.to_dict())
                if factura.estado == EstadoFactura.REVISADO:
                    factura.cambiar_estado(EstadoFactura.EXPORTADO)
                    self._repositorio.actualizar(factura)
        return len(facturas)

    def informe_mensual(self, anyo: int, mes: int) -> dict:
        """Informe de un mes: totales, IVA soportado y top proveedores.

        Solo cuenta facturas de ese mes (por fecha de factura).
        """
        facturas = [
            f for f in self._repositorio.listar() if f.fecha.year == anyo and f.fecha.month == mes
        ]
        por_categoria: dict[str, dict[str, Decimal]] = defaultdict(
            lambda: {"base": Decimal("0"), "iva": Decimal("0"), "total": Decimal("0"), "n": 0}
        )
        por_proveedor: Counter[str] = Counter()
        total_base = Decimal("0")
        total_iva = Decimal("0")
        total = Decimal("0")
        for factura in facturas:
            grupo = por_categoria[factura.categoria]
            grupo["base"] += factura.base
            grupo["iva"] += factura.iva_importe
            grupo["total"] += factura.total
            grupo["n"] += 1
            por_proveedor[factura.proveedor] += 1
            total_base += factura.base
            total_iva += factura.iva_importe
            total += factura.total
        return {
            "anyo": anyo,
            "mes": mes,
            "n_facturas": len(facturas),
            "total_base": str(total_base),
            "total_iva_soportado": str(total_iva),
            "total": str(total),
            "por_categoria": {
                categoria: {
                    "n": valores["n"],
                    "base": str(valores["base"]),
                    "iva": str(valores["iva"]),
                    "total": str(valores["total"]),
                }
                for categoria, valores in sorted(por_categoria.items())
            },
            "top_proveedores": por_proveedor.most_common(5),
            "pendientes": sum(1 for f in facturas if f.estado == EstadoFactura.PENDIENTE),
        }

    @staticmethod
    def mes_actual() -> tuple[int, int]:
        """Anyo y mes de hoy (fecha de negocio, zona del servidor)."""
        hoy = date.today()
        return hoy.year, hoy.month

    def registrar_gasto_mensaje(self, mensaje: dict) -> Gasto:
        """Registra un gasto llegado como mensaje (texto, audio o imagen).

        ``mensaje`` trae ``texto``, ``tipo`` ("texto", "audio" o
        "imagen") y, si se conoce, ``remitente``. Un mensaje de texto
        se parsea con ``extraer_gasto_texto``; un audio o una imagen
        queda como gasto pendiente de revision, sin inventar datos.
        El origen del gasto es el remitente cuando se conoce y, si
        no, el tipo de mensaje. Sin importe valido en el texto,
        lanza ``ValueError`` y no registra nada.
        """
        if not isinstance(mensaje, dict):
            raise TypeError(f"mensaje debe ser un dict, no {type(mensaje).__name__}")
        tipo = str(mensaje.get("tipo") or "texto").strip().lower()
        remitente = mensaje.get("remitente")
        if tipo in {"audio", "imagen"}:
            gasto = gasto_pendiente_revision(tipo, remitente)
        elif tipo == "texto":
            gasto = extraer_gasto_texto(str(mensaje.get("texto") or ""))
            gasto = con_origen(gasto, str(remitente) if remitente else tipo)
        else:
            raise ValueError(f"tipo de mensaje no soportado: {tipo!r}")
        self._gastos.append(gasto)
        return gasto

    def listar_gastos(self) -> list[Gasto]:
        """Todos los gastos registrados por mensaje (copia)."""
        return list(self._gastos)

    def informe_gastos_mensual(self, anyo: int, mes: int) -> dict:
        """Informe de gastos por mensaje de un mes, por categoria.

        Solo suman los gastos registrados (con importe conocido);
        los pendientes de revision se cuentan aparte y no entran
        en los totales, porque su importe aun no se conoce.
        """
        gastos = [g for g in self._gastos if g.fecha.year == anyo and g.fecha.month == mes]
        registrados = [g for g in gastos if g.estado is EstadoGasto.REGISTRADO]
        conteo: Counter[str] = Counter()
        totales: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
        total_general = Decimal("0")
        for gasto in registrados:
            conteo[gasto.categoria] += 1
            totales[gasto.categoria] += gasto.importe
            total_general += gasto.importe
        por_categoria = {
            categoria: {"n": conteo[categoria], "total": str(totales[categoria])}
            for categoria in sorted(totales)
        }
        return {
            "anyo": anyo,
            "mes": mes,
            "n_gastos": len(registrados),
            "total_general": str(total_general),
            "por_categoria": por_categoria,
            "pendientes_revision": sum(
                1 for g in gastos if g.estado is EstadoGasto.PENDIENTE_REVISION
            ),
        }

    def exportar_gastos_csv(self, destino: str | Path) -> int:
        """Exporta todos los gastos por mensaje a CSV.

        Cabeceras compatibles con una hoja de calculo: fecha,
        concepto, categoria, importe, origen, estado. Incluye los
        pendientes de revision (importe 0,00) para que se vean y
        se completen a mano. Devuelve el numero de filas.
        """
        campos = ["fecha", "concepto", "categoria", "importe", "origen", "estado"]
        with Path(destino).open("w", newline="", encoding="utf-8") as fichero:
            escritor = csv.DictWriter(fichero, fieldnames=campos)
            escritor.writeheader()
            for gasto in self._gastos:
                escritor.writerow(gasto.to_dict())
        return len(self._gastos)
