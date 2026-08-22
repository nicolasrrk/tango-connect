# tango-connect

Scripts de integración con Tango Gestión (Axoft) para el proyecto de
Analytics/BI/Claude: extracción de datos vía la API de Apertura de Tango
(clientes, artículos/stock, detalle de comprobantes de venta) y vía acceso
directo a SQL Server como plan alternativo para carga histórica.

## Contenido

- **`tango_api_client.py`** — cliente genérico para la API REST de Tango
  (Menú de usuario → Desarrollador): `Get`, `GetById`, `GetByFilter`,
  `GetApiLiveQueryData` (consulta por rango de fechas), `Create`, `Update`,
  `Delete`, sobre el patrón `{process}` (número de proceso interno de Tango)
  + `{view}`.
- **`resumen_por_punto_venta.py`** — trae el detalle de comprobantes de venta
  (proceso `17839`, endpoint `GetApiLiveQueryData`) para un rango de fechas,
  los agrupa por comprobante y por punto de venta (AFIP, 5 dígitos,
  extraído de `NRO_COMPROBANTE`), y mapea cada punto de venta a su
  sucursal/canal según el maestro de talonarios.
- **`diagnostico_gva23.py`** — script de verificación que confirmó que el
  campo `ID_GVA23` de las líneas de comprobante corresponde al **vendedor**
  (no al punto de venta).
- **`tango_connect.py`** — plan alternativo: conexión de solo lectura por
  `pyodbc` directo a la base SQL Server de Tango, para exploración del
  diccionario de datos y carga histórica masiva si la API no alcanza.

## Procesos de Tango confirmados (esta instalación)

| Entidad | Proceso | Endpoint | Estado |
|---|---|---|---|
| Clientes | `2567` | `Api/Get` | proceso confirmado, falta `view` |
| Artículos (catálogo) | `418` | `Api/Get` | funcionando (vista "Vista predeterminada") |
| Detalle de comprobantes (ventas) | `17839` | `Api/GetApiLiveQueryData` | funcionando, filtro por `fromDate`/`toDate` (`DD/MM/YYYY`) |

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # completar con datos reales (no se commitea)
```

`pyodbc` requiere el ODBC Driver 17/18 for SQL Server instalado, y en
Windows sin Visual Studio puede fallar el build del wheel — si solo se usa
la vía API, no hace falta instalarlo.

## Uso

```bash
python tango_api_client.py get 418 10 0 "Vista predeterminada"
python tango_api_client.py livequery 17839 01/07/2026 31/07/2026 10 0
python resumen_por_punto_venta.py 01/07/2026 31/07/2026
```

## Pendiente

- Confirmar `view` de Clientes.
- Ubicar costo de artículo (para margen) y saldos de stock por depósito.
- Resolver la ambigüedad de los puntos de venta `00002` y `00003`, que en el
  maestro de talonarios aparecen con más de una sucursal asociada según el
  tipo de comprobante.
