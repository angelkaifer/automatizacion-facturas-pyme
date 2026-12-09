"""Repositorio SQLite/Postgres con SQLAlchemy Core.

Una sola tabla ``facturas``. Funciona con SQLite (por defecto) y
con Postgres cambiando la URL: el codigo es el mismo porque solo
usa SQLAlchemy Core, sin dialecto especifico.
"""

from __future__ import annotations

from sqlalchemy import (
    Column,
    Date,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    create_engine,
    select,
)
from sqlalchemy.engine import Engine

from ..dominio.modelos import EstadoFactura, Factura, factura_desde_dict

metadata = MetaData()

tabla_facturas = Table(
    "facturas",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("numero", String(60), nullable=False),
    Column("proveedor", String(200), nullable=False),
    Column("fecha", Date, nullable=False),
    Column("base", Numeric(12, 2), nullable=False),
    Column("tipo_iva", Numeric(5, 2), nullable=False),
    Column("iva_importe", Numeric(12, 2), nullable=False),
    Column("total", Numeric(12, 2), nullable=False),
    Column("concepto", String(500), nullable=False, default=""),
    Column("categoria", String(100), nullable=False, default="sin clasificar"),
    Column("estado", String(20), nullable=False, default=EstadoFactura.PENDIENTE.value),
    Column("huella", String(64), nullable=False, unique=True),
)


def _fila_a_factura(fila: dict) -> Factura:
    factura = factura_desde_dict(
        {
            "id": fila["id"],
            "numero": fila["numero"],
            "proveedor": fila["proveedor"],
            "fecha": fila["fecha"],
            "base": fila["base"],
            "tipo_iva": fila["tipo_iva"],
            "total": fila["total"],
            "concepto": fila["concepto"],
            "categoria": fila["categoria"],
            "estado": fila["estado"],
        }
    )
    return factura


class RepositorioSQL:
    """Repositorio SQLAlchemy Core sobre SQLite o Postgres."""

    def __init__(self, url: str) -> None:
        self._motor: Engine = create_engine(url)
        metadata.create_all(self._motor)

    def guardar(self, factura: Factura) -> Factura:
        datos = {
            "numero": factura.numero,
            "proveedor": factura.proveedor,
            "fecha": factura.fecha,
            "base": factura.base,
            "tipo_iva": factura.tipo_iva,
            "iva_importe": factura.iva_importe,
            "total": factura.total,
            "concepto": factura.concepto,
            "categoria": factura.categoria,
            "estado": factura.estado.value,
            "huella": factura.huella(),
        }
        with self._motor.begin() as conexion:
            resultado = conexion.execute(tabla_facturas.insert().values(**datos))
            factura.id = resultado.inserted_primary_key[0]
        return factura

    def actualizar(self, factura: Factura) -> Factura:
        with self._motor.begin() as conexion:
            resultado = conexion.execute(
                tabla_facturas.update()
                .where(tabla_facturas.c.id == factura.id)
                .values(
                    categoria=factura.categoria,
                    estado=factura.estado.value,
                    concepto=factura.concepto,
                )
            )
            if resultado.rowcount == 0:
                raise ValueError(f"no existe ninguna factura con id {factura.id}")
        return factura

    def buscar_por_id(self, factura_id: int) -> Factura | None:
        with self._motor.connect() as conexion:
            fila = (
                conexion.execute(select(tabla_facturas).where(tabla_facturas.c.id == factura_id))
                .mappings()
                .first()
            )
        return _fila_a_factura(dict(fila)) if fila else None

    def listar(self, estado: EstadoFactura | None = None) -> list[Factura]:
        consulta = select(tabla_facturas).order_by(tabla_facturas.c.id)
        if estado is not None:
            consulta = consulta.where(tabla_facturas.c.estado == estado.value)
        with self._motor.connect() as conexion:
            filas = conexion.execute(consulta).mappings().all()
        return [_fila_a_factura(dict(fila)) for fila in filas]

    def huellas(self) -> set[str]:
        with self._motor.connect() as conexion:
            valores = conexion.execute(select(tabla_facturas.c.huella)).scalars().all()
        return set(valores)
