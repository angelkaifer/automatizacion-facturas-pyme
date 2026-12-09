# Verificación

Comprobación real del proyecto, ejecutada el 2026-12-09 en esta VM
(Python 3.12.3, sin GitHub, sin servicios de pago, gasto 0 €).

## Entorno

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

Instalación correcta. Aviso menor de setuptools al instalar con la
forma antigua de `license` en `pyproject.toml`, corregido cambiando a
`license = "EUPL-1.2"` y reinstalado sin avisos relevantes.

## Tests

```bash
.venv/bin/python -m pytest -q
# 40 passed, 1 warning in 1.07s
```

40 tests (mínimo exigido: 12). Cubren: cálculo de IVA (21 % y 4 %),
total incoherente, tipo de IVA no vigente, transiciones de estado,
huella de duplicado, clasificación por proveedor/concepto/prioridad,
carga de reglas desde JSON, parser de texto, importe europeo,
ingesta, duplicado en servicio, revisión, exportación a CSV,
informe mensual (enero y mes vacío), repositorio SQL en SQLite y API
(201, 409 duplicado, 422 total incoherente, listar/revisar/informe),
más 9 tests nuevos de gastos por mensaje: parseo con coma y con
punto, fecha ISO y fecha por defecto, categoría por palabra clave
(comida, transporte, suministros, material, otros), importe cero o
ausente rechazado (y no registrado), audio/imagen en pendiente de
revisión sin inventar datos, registro por mensaje con remitente,
informe mensual de gastos por categoría y exportación a CSV con
cabeceras de hoja de cálculo.

Aviso restante (no es un fallo): `StarletteDeprecationWarning` por
usar `httpx` con `starlette.testclient`; se resuelve instalando
`httpx2` cuando se actualice Starlette. No afecta a los tests.

## Calidad

```bash
.venv/bin/ruff check src tests scripts   # All checks passed!
.venv/bin/ruff format --check src tests scripts  # 26 files already formatted
```

Durante la verificación se corrigieron 2 fallos reales:

1. `RepositorioMemoria` fallaba con `max()` sobre lista vacía al
   crear el repositorio sin facturas. Corregido con `default=0`.
2. Redondeo de IVA: `Decimal.quantize` usa por defecto
   ROUND_HALF_EVEN, y 38,50 € al 21 % daba 8,08 € en vez de 8,09 €,
   dejando base + IVA un céntimo por debajo del total. Corregido a
   ROUND_HALF_UP (redondeo fiscal habitual en España). Tras el cambio
   el informe de enero cuadra exacto: base 293,50 + IVA 61,64 =
   total 355,14.

## CLI sobre los ejemplos

```bash
facturas --db sqlite:////tmp/verif.db ingestar examples/factura_ejemplo_1.pdf
# ingestada 1: Endesa Energia SA F-2026-001 145.20 EUR [suministros]

facturas --db sqlite:////tmp/verif.db ingestar examples/facturas_ejemplo.csv
# duplicado, se omite: Endesa Energia SA F-2026-001 (ya estaba por el PDF)
# 9 factura(s) ingestada(s)  -> 10 facturas distintas en total

facturas --db sqlite:////tmp/verif.db ingestar examples/facturas_ejemplo.xlsx
# 0 factura(s) ingestada(s), las 10 detectadas como duplicadas

facturas --db sqlite:////tmp/verif.db informe 2026-01
# 4 facturas, base 293.50 EUR, IVA soportado 61.64 EUR, total 355.14 EUR

facturas --db sqlite:////tmp/verif.db informe 2026-02
# 6 facturas, base 1395.00 EUR, IVA soportado 286.15 EUR, total 1681.15 EUR
```

Revisión y exportación:

```bash
facturas --db sqlite:////tmp/verif.db revisar 1  # ... hasta 5
facturas --db sqlite:////tmp/verif.db exportar salida/facturas.csv
# 5 factura(s) exportadas a salida/facturas.csv
```

`salida/facturas.csv` contiene las 5 facturas revisadas con
`id,numero,proveedor,fecha,base,tipo_iva,iva_importe,total,concepto,categoria,estado`.
Tras exportar: 5 en estado `exportado`, 5 en `pendiente`
(comprobado con `listar --estado`).

## API en vivo

```bash
.venv/bin/uvicorn facturas.transporte.api:app --port 8123
curl http://127.0.0.1:8123/salud
# {"estado":"ok"}
curl -X POST http://127.0.0.1:8123/facturas -d '{...F-2026-001...}'
# 201, categoria "suministros", iva_importe "25.20", estado "pendiente"
curl http://127.0.0.1:8123/informe/2026/1
# n_facturas 1, total_base 120.00, total_iva_soportado 25.20, total 145.20
# segundo POST identico -> {"detail":"duplicado: ..."} (409)
```

Nota: el puerto 8001 estaba ocupado por otra aplicación en esta VM
(respondía `{"estado":"ok","empresa":"Mi Pyme"}`), por eso la prueba
en vivo se hizo en el 8123. El puerto por defecto del proyecto sigue
siendo el 8000 (`FACTURAS_PUERTO`).

## Pendiente / no verificado

- Postgres real: el repositorio es SQLAlchemy Core y el código es el
  mismo para SQLite y Postgres, pero solo se ha probado con SQLite
  (no hay Postgres disponible en esta VM para esta tarea).
- PDF con texto escaneado (imagen): `pypdf` solo extrae texto; un PDF
  escaneado requeriría OCR (Tesseract) y queda fuera del alcance.

## Gastos por mensaje (revisión 2026-12-09)

Comprobación real de `src/facturas/dominio/gastos.py` y de los
métodos nuevos de `ServicioFacturas`, ejecutada con el `.venv` del
proyecto (Python 3.12.3):

```bash
.venv/bin/python -m pytest -q tests/test_gastos.py
# 9 passed in 0.04s
.venv/bin/python -m pytest -q
# 40 passed, 1 warning in 1.07s
.venv/bin/ruff check src tests && .venv/bin/ruff format --check src tests
# All checks passed! / 25 files already formatted
```

Demo ejecutada con un script Python directo sobre el servicio
(repositorio en memoria, sin API ni CLI para gastos todavía):

```python
s.registrar_gasto_mensaje({"tipo": "texto", "texto": "gasto 25,50 comida 2026-12-02", "remitente": "Maria"})
s.registrar_gasto_mensaje({"tipo": "texto", "texto": "25.50 € taxi 2026-12-02"})
s.registrar_gasto_mensaje({"tipo": "texto", "texto": "factura 120,00 luz 2026-12-05"})
s.registrar_gasto_mensaje({"tipo": "audio", "texto": "", "remitente": "Maria"})
s.informe_gastos_mensual(2026, 12)
# {'anyo': 2026, 'mes': 12, 'n_gastos': 3, 'total_general': '171.00',
#  'por_categoria': {'comida': {'n': 1, 'total': '25.50'},
#   'suministros': {'n': 1, 'total': '120.00'},
#   'transporte': {'n': 1, 'total': '25.50'}}, 'pendientes_revision': 1}
s.exportar_gastos_csv("/tmp/gastos_verif.csv")
# 4 filas
```

Contenido real de `/tmp/gastos_verif.csv`:

```csv
fecha,concepto,categoria,importe,origen,estado
2026-12-02,comida,comida,25.50,Maria,registrado
2026-12-02,taxi,transporte,25.50,texto,registrado
2026-12-05,luz,suministros,120.00,texto,registrado
2026-12-09,audio pendiente de revisión (Maria),otros,0.00,audio,pendiente_revision
```

Limitaciones confirmadas en esta revisión: los gastos por mensaje
viven solo en memoria (no hay tabla de gastos en el repositorio SQL
y se pierden al reiniciar si no se exportan a CSV); el audio y la
imagen no se transcriben ni se procesan con OCR, quedan pendientes
de revisión con importe 0,00; y no hay todavía CLI ni endpoint de
API para gastos (solo servicio y dominio, cubiertos por tests).
