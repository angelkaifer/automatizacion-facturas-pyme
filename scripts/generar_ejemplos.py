"""Genera los ficheros de ejemplo del proyecto.

Lee ``examples/facturas_ejemplo.csv`` y genera:
- un PDF por cada una de las 3 primeras facturas (PDF minimo valido,
  sin dependencias externas, con el mismo formato de texto que el
  parser del dominio sabe leer);
- ``examples/facturas_ejemplo.xlsx`` con las mismas 10 facturas.

Todas las empresas y cifras son inventadas. Uso:
    python scripts/generar_ejemplos.py
"""

from __future__ import annotations

import csv
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLOS = RAIZ / "examples"


def _escapar(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def escribir_pdf_minimo(ruta: Path, lineas: list[str]) -> None:
    """Escribe un PDF valido con las lineas dadas en Helvetica 12."""
    contenido = "BT /F1 12 Tf 50 750 Td 16 TL\n"
    contenido += "\n".join(f"({_escapar(linea)}) Tj T*" for linea in lineas)
    contenido += "\nET"
    flujo = contenido.encode("latin-1", errors="replace")
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n" % len(flujo) + flujo + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    salida = bytearray(b"%PDF-1.4\n")
    offsets = []
    for numero, objeto in enumerate(objetos, start=1):
        offsets.append(len(salida))
        salida += f"{numero} 0 obj\n".encode() + objeto + b"\nendobj\n"
    inicio_xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n".encode()
    salida += b"0000000000 65535 f \n"
    for desplazamiento in offsets:
        salida += f"{desplazamiento:010d} 00000 n \n".encode()
    salida += (
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n"
    ).encode()
    ruta.write_bytes(bytes(salida))


def main() -> int:
    """Genera los PDF y el Excel de ejemplo desde el CSV."""
    with (EJEMPLOS / "facturas_ejemplo.csv").open(newline="", encoding="utf-8") as fichero:
        filas = list(csv.DictReader(fichero))
    for indice, fila in enumerate(filas[:3], start=1):
        lineas = [
            "FACTURA",
            f"Numero: {fila['numero']}",
            f"Proveedor: {fila['proveedor']}",
            f"Fecha: {fila['fecha']}",
            f"Concepto: {fila['concepto']}",
            f"Base: {fila['base']}",
            f"IVA: {fila['tipo_iva']}",
            f"Total: {fila['total']}",
        ]
        destino = EJEMPLOS / f"factura_ejemplo_{indice}.pdf"
        escribir_pdf_minimo(destino, lineas)
        print(f"generado {destino.name}")
    from openpyxl import Workbook

    libro = Workbook()
    hoja = libro.active
    hoja.title = "Facturas"
    hoja.append(["numero", "proveedor", "fecha", "base", "tipo_iva", "total", "concepto"])
    for fila in filas:
        hoja.append(
            [
                fila["numero"],
                fila["proveedor"],
                fila["fecha"],
                float(fila["base"]),
                float(fila["tipo_iva"]),
                float(fila["total"]),
                fila["concepto"],
            ]
        )
    destino_xlsx = EJEMPLOS / "facturas_ejemplo.xlsx"
    libro.save(destino_xlsx)
    print(f"generado {destino_xlsx.name} ({len(filas)} filas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
