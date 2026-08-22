"""
tango_connect.py

Primer paso del pipeline Tango -> PostgreSQL -> BI/Claude:
conectarse por red a la base SQL Server de Tango Gestión y explorar
qué tablas existen, para poder mapear el diccionario de datos real
de ESTA instalación (varía según versión/módulos instalados).

Uso:
    1. Copiar .env.example a .env y completar server/db/usuario/clave.
    2. pip install -r requirements.txt
    3. python tango_connect.py                -> prueba conexión y cuenta tablas
    4. python tango_connect.py listar          -> lista todas las tablas
    5. python tango_connect.py buscar cliente   -> busca tablas/columnas que
                                                    contengan "cliente" en el nombre
"""

import sys
import os
import pyodbc
from dotenv import load_dotenv

load_dotenv()

REQUIRED_VARS = ["TANGO_DB_SERVER", "TANGO_DB_NAME", "TANGO_DB_USER", "TANGO_DB_PASSWORD"]


def get_connection():
    faltantes = [v for v in REQUIRED_VARS if not os.getenv(v)]
    if faltantes:
        sys.exit(
            "Faltan variables en .env: " + ", ".join(faltantes) +
            "\n(copiá .env.example a .env y completá los datos reales)"
        )

    driver = os.getenv("TANGO_DB_DRIVER", "ODBC Driver 17 for SQL Server")
    conn_str = (
        f"DRIVER={{{driver}}};"
        f"SERVER={os.getenv('TANGO_DB_SERVER')};"
        f"DATABASE={os.getenv('TANGO_DB_NAME')};"
        f"UID={os.getenv('TANGO_DB_USER')};"
        f"PWD={os.getenv('TANGO_DB_PASSWORD')};"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, timeout=10)


def probar_conexion():
    con = get_connection()
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'")
    total = cur.fetchone()[0]
    print(f"Conexión OK. La base tiene {total} tablas.")
    con.close()


def listar_tablas():
    con = get_connection()
    cur = con.cursor()
    cur.execute("""
        SELECT TABLE_SCHEMA, TABLE_NAME
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_TYPE = 'BASE TABLE'
        ORDER BY TABLE_SCHEMA, TABLE_NAME
    """)
    for schema, nombre in cur.fetchall():
        print(f"{schema}.{nombre}")
    con.close()


def buscar(palabra):
    """
    Tango no siempre nombra las tablas de forma obvia (ej. Artículos
    puede vivir en una tabla llamada STA11). Esta función busca la
    palabra tanto en nombres de tabla como de columna, para ayudar a
    ubicar dónde está cada dato real en esta instalación puntual.
    """
    con = get_connection()
    cur = con.cursor()

    print(f"--- Tablas cuyo nombre contiene '{palabra}' ---")
    cur.execute("""
        SELECT TABLE_SCHEMA, TABLE_NAME
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_TYPE = 'BASE TABLE' AND TABLE_NAME LIKE ?
        ORDER BY TABLE_NAME
    """, f"%{palabra}%")
    for schema, nombre in cur.fetchall():
        print(f"  {schema}.{nombre}")

    print(f"--- Columnas cuyo nombre contiene '{palabra}' (con su tabla) ---")
    cur.execute("""
        SELECT TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME, DATA_TYPE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE COLUMN_NAME LIKE ?
        ORDER BY TABLE_NAME, COLUMN_NAME
    """, f"%{palabra}%")
    for schema, tabla, columna, tipo in cur.fetchall():
        print(f"  {schema}.{tabla}.{columna} ({tipo})")

    con.close()


if __name__ == "__main__":
    args = sys.argv[1:]

    if not args:
        probar_conexion()
    elif args[0] == "listar":
        listar_tablas()
    elif args[0] == "buscar" and len(args) > 1:
        buscar(args[1])
    else:
        print(__doc__)
