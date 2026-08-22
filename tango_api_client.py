"""
tango_api_client.py

Cliente genérico para la API REST de Tango (Menú de usuario -> Desarrollador),
usando el patrón Api/Get, Api/GetById, Api/GetByFilter, Api/Create,
Api/Update, Api/Delete sobre un "process" (número de proceso interno de
Tango) y una "view" (vista de campos, la misma que usa Generador de
Listados / Tango Live).

Uso:
    1. Completar .env con TANGO_API_BASE_URL, TANGO_API_TOKEN, TANGO_API_COMPANY.
    2. pip install -r requirements.txt   (agrega "requests" si no está)
    3. Ejemplos:
       python tango_api_client.py get 2567 10 0 vista_default
       python tango_api_client.py filtro 2567 vista_default "Fecha >= '2026-07-01' AND Fecha <= '2026-07-31'"
       python tango_api_client.py porid 2567 12345

Nota: los números de "process" y "view" son propios de cada instalación de
Tango -- todavía hay que confirmarlos (ver conversación). Este cliente no
inventa ninguno, son parámetros que se pasan por línea de comandos o se
completan en PROCESOS más abajo una vez confirmados.
"""

import os
import sys
import json
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("TANGO_API_BASE_URL", "").rstrip("/")
TOKEN = os.getenv("TANGO_API_TOKEN", "")
COMPANY = os.getenv("TANGO_API_COMPANY", "")

# Completar acá una vez confirmados los números reales de esta instalación,
# para no tener que recordarlos/pasarlos a mano cada vez.
PROCESOS = {
    "clientes":           {"process": "2567", "view": None},  # view: confirmar valor precargado
    # view: Tango ofrece varias vistas predefinidas para Artículos (Simples,
    # Fórmulas, Kits, Bases, Combinaciones, Habilitados, etc.). Usamos la
    # predeterminada para traer el set estándar de campos de todo el catálogo.
    "articulos_stock":    {"process": "418", "view": "Vista predeterminada"},
    # Detalle de comprobantes usa un endpoint distinto (GetApiLiveQueryData,
    # con fromDate/toDate en formato DD/MM/YYYY en vez de {view}) -- ver
    # get_live_query_data() más abajo. Confirmado funcionando.
    "detalle_comprobantes": {"process": "17839"},
    # "comprobantes_venta": {"process": None, "view": None},  # completar con la Apertura de Ventas
}


def _headers():
    faltantes = [n for n, v in [("TANGO_API_BASE_URL", BASE_URL),
                                 ("TANGO_API_TOKEN", TOKEN),
                                 ("TANGO_API_COMPANY", COMPANY)] if not v]
    if faltantes:
        sys.exit("Faltan variables en .env: " + ", ".join(faltantes))
    return {
        "ApiAuthorization": TOKEN,
        "Company": COMPANY,
    }


# Confirmado con el cURL real que devuelve la propia interfaz de Tango:
#   GET {BASE_URL}/Api/Get?process=...&pageSize=...&pageIndex=...&view=...
# Todos los parámetros van como query string, NO como segmentos de la URL.
# GetById/GetByFilter/Create/Update/Delete se asumen con el mismo estilo
# (query string) hasta confirmar cada uno con su propio cURL de prueba.

def get(process, page_size=10, page_index=0, view=""):
    url = f"{BASE_URL}/Api/Get"
    params = {"process": process, "pageSize": page_size, "pageIndex": page_index, "view": view}
    r = requests.get(url, headers=_headers(), params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def get_by_id(process, record_id):
    url = f"{BASE_URL}/Api/GetById"
    params = {"process": process, "id": record_id}
    r = requests.get(url, headers=_headers(), params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def get_by_filter(process, view, filtro_sql):
    url = f"{BASE_URL}/Api/GetByFilter"
    params = {"process": process, "view": view, "filtroSql": filtro_sql}
    r = requests.get(url, headers=_headers(), params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def get_live_query_data(process, from_date="", to_date="", page_size=10, page_index=0, custom_query=0):
    """
    Api/GetApiLiveQueryData -- variante pensada para procesos "grandes"
    (ej. Detalle de comprobantes) que no usan {view} sino un rango de
    fechas directo (fromDate/toDate) + un customQuery opcional.
    Formato de fecha todavía sin confirmar -- se prueba con ISO (YYYY-MM-DD).
    """
    url = f"{BASE_URL}/Api/GetApiLiveQueryData"
    params = {
        "process": process,
        "fromDate": from_date,
        "toDate": to_date,
        "pageSize": page_size,
        "pageIndex": page_index,
        "customQuery": custom_query,
    }
    r = requests.get(url, headers=_headers(), params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def create(process, payload: dict):
    url = f"{BASE_URL}/Api/Create"
    r = requests.post(url, headers=_headers(), params={"process": process}, json=payload, timeout=30)
    r.raise_for_status()
    return r.json()


def update(process, payload: dict):
    url = f"{BASE_URL}/Api/Update"
    r = requests.put(url, headers=_headers(), params={"process": process}, json=payload, timeout=30)
    r.raise_for_status()
    return r.json()


def delete(process, record_id):
    url = f"{BASE_URL}/Api/Delete"
    params = {"process": process, "id": record_id}
    r = requests.delete(url, headers=_headers(), params=params, timeout=30)
    r.raise_for_status()
    return r.json()


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(0)

    accion = args[0]
    try:
        if accion == "get":
            proceso, tam, pagina, vista = args[1], int(args[2]), int(args[3]), args[4]
            resultado = get(proceso, tam, pagina, vista)
        elif accion == "porid":
            proceso, id_ = args[1], args[2]
            resultado = get_by_id(proceso, id_)
        elif accion == "filtro":
            proceso, vista, filtro = args[1], args[2], args[3]
            resultado = get_by_filter(proceso, vista, filtro)
        elif accion == "livequery":
            # python tango_api_client.py livequery 17839 2026-07-01 2026-07-31 10 0
            proceso = args[1]
            desde = args[2] if len(args) > 2 else ""
            hasta = args[3] if len(args) > 3 else ""
            tam = int(args[4]) if len(args) > 4 else 10
            pagina = int(args[5]) if len(args) > 5 else 0
            resultado = get_live_query_data(proceso, desde, hasta, tam, pagina)
        else:
            print(__doc__)
            sys.exit(0)
    except requests.HTTPError as e:
        sys.exit(f"Error HTTP: {e.response.status_code} -- {e.response.text}")

    print(json.dumps(resultado, indent=2, ensure_ascii=False))
