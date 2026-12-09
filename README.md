# Automatizador de facturas para pymes

Ingesta de facturas en PDF, CSV y Excel, clasificación del gasto por
reglas configurables, validación de importes y fechas, detección de
duplicados, bandeja de entrada con estados, exportación a CSV e
informe mensual. Con CLI y API FastAPI mínima. Además, registro de
gastos del día a día desde mensajes de texto ("gasto 25,50 comida"),
con informe por categoría y exportación a hoja de cálculo.

La "IA" es clasificación por reglas + extracción determinista, con un
puerto (`Clasificador`) para conectar un LLM externo después sin
cambiar el dominio. Sin llamadas a ninguna API de pago.

## Probar con interfaz

Sin saber comandos ni rutas, en 3 pasos:

1. Clonar el repositorio (o descargar la carpeta del proyecto).
2. Doble clic en `iniciar.bat` (Windows) o `./iniciar.sh` (Linux).
3. Se abre el navegador en <http://127.0.0.1:8101/> con la interfaz.

El lanzador crea el entorno virtual si no existe, instala las
dependencias, regenera los ficheros de ejemplo e ingiere las 10
facturas de ejemplo en una base de demo (`facturas_demo.db`, sin
tocar `facturas.db`). Desde la interfaz se puede: ingerir los
ejemplos, subir facturas (PDF, CSV, Excel, TXT), crear una factura
a mano, ver la bandeja y revisar, descargar el CSV de revisadas,
ver el informe mensual y registrar gastos por mensaje.

## Problema que resuelve

Una pyme recibe decenas de facturas al mes por email y papel. Alguien
tiene que abrirlas una a una, apuntar proveedor, base, IVA y total,
clasificar el gasto y pasarlo al contable. Este proyecto automatiza
ese trabajo: ingiere los documentos, extrae los datos, clasifica,
valida que base + IVA cuadre con el total, avisa de duplicados y deja
todo listo para revisar, exportar e informar.

## Estructura

```
src/facturas/
  dominio/          Factura, estados, reglas de clasificacion,
                    parser de texto, duplicados, validaciones,
                    gastos por mensaje (Gasto, extraer_gasto_texto)
  aplicacion/       ServicioFacturas (casos de uso) y puertos
  infraestructura/ Repositorio SQL (SQLite/Postgres, SQLAlchemy Core),
                    repositorio en memoria, extractores PDF/CSV/Excel,
                    ajustes por entorno
  transporte/       CLI (facturas) y API FastAPI
config/reglas.json  Reglas de clasificacion editables sin tocar codigo
examples/           10 facturas inventadas (CSV, Excel y 3 PDF)
tests/              pytest (dominio, servicio, repositorio, API)
scripts/            Generador de los ficheros de ejemplo
```

## Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # opcional; por defecto usa SQLite local
```

## Uso

### CLI

```bash
# Ingerir un CSV con 10 facturas de ejemplo
facturas ingestar examples/facturas_ejemplo.csv

# Ingerir un PDF de ejemplo
facturas ingestar examples/factura_ejemplo_1.pdf

# Ver la bandeja de entrada
facturas listar
facturas listar --estado pendiente

# Revisar una factura (pendiente -> revisado)
facturas revisar 1

# Exportar las revisadas a CSV (pasan a estado exportado)
facturas exportar salida/facturas.csv

# Informe mensual
facturas informe 2026-01
```

### API

```bash
facturas servir            # http://127.0.0.1:8101, interfaz en / y docs en /docs
```

| Método | Ruta | Descripción |
| ------ | ---- | ----------- |
| GET | `/` | Interfaz web (bandeja, ingesta, informe, gastos) |
| GET | `/salud` | Comprobación de vida |
| POST | `/facturas` | Crea una factura (409 si es duplicada, 422 si el total no cuadra) |
| POST | `/facturas/archivo` | Ingiere un fichero subido (PDF, CSV, Excel, TXT) |
| POST | `/ejemplos/ingerir` | Ingiere el CSV de ejemplo (10 facturas) |
| POST | `/ejemplos/regenerar` | Regenera los PDF y el Excel de ejemplo desde el CSV |
| POST | `/gastos` | Registra un gasto por mensaje |
| GET | `/gastos` | Gastos por mensaje registrados |
| GET | `/gastos/informe/{anyo}/{mes}` | Informe mensual de gastos por mensaje |
| GET | `/gastos/exportar` | CSV con los gastos por mensaje |
| GET | `/facturas?estado=` | Bandeja de entrada |
| GET | `/facturas/{id}` | Una factura |
| POST | `/facturas/{id}/revisar` | pendiente -> revisado |
| GET | `/informe/{anyo}/{mes}` | Totales, IVA soportado, por categoría y top proveedores |
| GET | `/exportar` | CSV de revisadas (las marca como exportadas) |

Ejemplo:

```bash
curl -X POST http://127.0.0.1:8101/facturas \
  -H 'Content-Type: application/json' \
  -d '{"numero":"F-2026-001","proveedor":"Endesa Energia SA",
       "fecha":"2026-01-15","base":120.00,"tipo_iva":21,
       "total":145.20,"concepto":"Suministro electrico enero"}'
```

## Reglas de clasificación

En `config/reglas.json`, una lista de reglas con `patron`,
`categoria`, `campo` (`proveedor` o `concepto`) y `prioridad`.
Gana la regla de mayor prioridad que case. Ejemplo:

```json
{"patron": "endesa", "categoria": "suministros", "campo": "proveedor", "prioridad": 50}
```

## Registro de gastos por mensaje

Para gastos pequeños del día a día no hace falta una factura
completa: basta un mensaje de texto. `ServicioFacturas.registrar_gasto_mensaje`
acepta un dict con `texto`, `tipo` (`texto`, `audio` o `imagen`)
y `remitente` opcional, y devuelve un `Gasto` (dataclass frozen,
importe `Decimal` mayor que cero, fecha, concepto, categoría y origen).

```python
servicio.registrar_gasto_mensaje(
    {"tipo": "texto", "texto": "gasto 25,50 comida", "remitente": "Maria"}
)
servicio.registrar_gasto_mensaje(
    {"tipo": "texto", "texto": "25.50 € taxi 2026-12-02"}
)
servicio.informe_gastos_mensual(2026, 12)   # totales por categoría
servicio.exportar_gastos_csv("salida/gastos.csv")
```

El parser (`extraer_gasto_texto`) admite importe con coma o punto
decimal (y punto de miles, `1.234,56`), fecha ISO opcional (si no
viene, se usa la fecha de hoy) y clasifica por palabras clave:

| Palabras del concepto | Categoría |
| --------------------- | --------- |
| comida, restaurante, almuerzo | comida |
| taxi, transporte, gasolina | transporte |
| luz, electricidad, agua, gas | suministros |
| material, papelería, oficina | material |
| ninguna de las anteriores | otros |

Sin importe, o con importe cero o negativo, el mensaje se rechaza
con `ValueError` y no se registra nada.

**Limitación honesta:** un mensaje de audio o de imagen no se
transcribe ni se procesa con OCR en este proyecto. Queda como gasto
en estado `pendiente_revision`, con importe 0,00 y el concepto
"audio/imagen pendiente de revisión", para que una persona lo revise
y lo complete. No se inventa ningún dato.

El informe mensual de gastos (`informe_gastos_mensual`) da el número
de gastos, el total general y el total por categoría; los pendientes
de revisión se cuentan aparte y no entran en los totales, porque su
importe aún no se conoce. La exportación a CSV usa cabeceras
compatibles con una hoja de cálculo (`fecha, concepto, categoria,
importe, origen, estado`) e incluye los pendientes para completarlos
a mano. Los gastos por mensaje viven solo en memoria en esta versión:
se pierden al reiniciar si no se exportan antes a CSV.

## Base de datos

SQLite por defecto (`facturas.db`). Para Postgres, en `.env`:

```
FACTURAS_DATABASE_URL=postgresql+psycopg://usuario:clave@localhost:5432/facturas
```

El mismo repositorio SQLAlchemy Core sirve para ambas.

## Regenerar los ejemplos

```bash
python scripts/generar_ejemplos.py
```

Todas las empresas, números y cifras de `examples/` son inventados.

## Tests y calidad

```bash
pytest -q
ruff check src tests
ruff format --check src tests
```

## Verificación

Ver `VERIFICACION.md` (resultados reales de la última comprobación:
venv, pytest, ruff, CLI sobre los ejemplos y CSV/informe generados).
