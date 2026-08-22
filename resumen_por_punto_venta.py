"""
resumen_por_punto_venta.py

Trae todas las líneas de "Detalle de comprobantes" (proceso 17839) para un
rango de fechas, las agrupa por comprobante (NRO_COMPROBANTE) y después por
punto de venta (usamos ID_GVA23 como identificador -- ver nota abajo) para
mostrar comprobantes separados por punto de venta.

Punto de venta: se extrae de los primeros 4 dígitos numéricos de
NRO_COMPROBANTE (después de la letra de comprobante), que es el estándar
AFIP de punto de venta. Confirmado con diagnostico_gva23.py que ID_GVA23
NO es punto de venta sino el vendedor (correlaciona 1 a 1 con
NOMBRE_VENDEDOR) -- se deja ese dato aparte, no se usa para agrupar acá.

Uso:
    python resumen_por_punto_venta.py 01/07/2026 31/07/2026
"""

import re
import sys
from collections import defaultdict
from tango_api_client import get_live_query_data

PROCESO_DETALLE_COMPROBANTES = "17839"


def extraer_punto_venta(nro_comprobante):
    # PV AFIP de 5 dígitos, confirmado contra el maestro de talonarios real
    # (00010, 00013, 00014, 00012, 00001, 00002, 00003 -- todos de 5 dígitos).
    m = re.match(r"^([A-Z])(\d{5})(\d+)$", nro_comprobante)
    return m.group(2) if m else "???"


# Maestro de talonarios (pasado por el usuario, captura de pantalla de Tango).
# OJO: el punto de venta "00003" aparece en dos talonarios distintos con
# sucursal distinta (CTA 1: "PAMPA Y KIDS LOCALES" manual: comprobantes 30-33;
# CTA 2: "KIDS LOCAL" tique: comprobantes 9003/9006) -- igual con "00002"
# ("MAYORISTA" en tique 9002/9005 vs. no listado como sucursal propia en
# CTA 1). Probablemente correspondan a dos cuentas/empresas o registros IVA
# distintos dentro de la misma base. Se resuelve como "posible ambigüedad"
# hasta confirmar con el maestro completo de talonarios (no solo esta vista).
SUCURSAL_POR_PV = {
    "00010": "WEB - MERCADO LIBRE",
    "00013": "LOCAL PAMPA",
    "00014": "LOCAL PAMPA",
    "00012": "LOCAL KIDS",
    "00001": "PAMPA LOCAL",
    "00003": "PAMPA Y KIDS LOCALES / KIDS LOCAL (ambiguo -- ver nota arriba)",
    "00002": "MAYORISTA / KIDS LOCAL (ambiguo -- ver nota arriba)",
}


def sucursal_de(pv):
    return SUCURSAL_POR_PV.get(pv, f"(sin mapear: {pv})")


def traer_todo(desde, hasta, page_size=200):
    filas = []
    pagina = 0
    while True:
        resp = get_live_query_data(PROCESO_DETALLE_COMPROBANTES, desde, hasta, page_size, pagina)
        if not resp.get("succeeded"):
            sys.exit(f"Error de la API: {resp.get('message')}")
        data = resp["resultData"]
        filas.extend(data["list"])
        if not data["hasNextPage"]:
            break
        pagina += 1
    return filas


def agrupar(filas):
    # Un comprobante = mismo NRO_COMPROBANTE (puede tener varias líneas/artículos)
    comprobantes = {}
    for f in filas:
        nro = f["NRO_COMPROBANTE"]
        if nro not in comprobantes:
            comprobantes[nro] = {
                "fecha": f["FECHA_DE_EMISION"],
                "tipo": f["TIPO_COMPROBANTE"],
                "vendedor": f["NOMBRE_VENDEDOR"],
                "cliente": f["RAZON_SOCIAL"],
                "punto_venta": extraer_punto_venta(nro),
                "total": 0.0,
                "lineas": 0,
            }
        comprobantes[nro]["total"] += f["TOTAL"] or 0.0
        comprobantes[nro]["lineas"] += 1

    por_punto_venta = defaultdict(list)
    for nro, c in comprobantes.items():
        por_punto_venta[c["punto_venta"]].append((nro, c))

    return por_punto_venta


if __name__ == "__main__":
    desde = sys.argv[1] if len(sys.argv) > 1 else "01/07/2026"
    hasta = sys.argv[2] if len(sys.argv) > 2 else "31/07/2026"

    filas = traer_todo(desde, hasta)
    por_pv = agrupar(filas)

    print(f"Período {desde} a {hasta} -- {len(filas)} líneas de detalle\n")

    for pv in sorted(por_pv.keys(), key=lambda x: (x is None, x)):
        comprobantes = por_pv[pv]
        total_pv = sum(c["total"] for _, c in comprobantes)
        print(f"=== PV {pv} ({sucursal_de(pv)}) -- {len(comprobantes)} comprobantes -- total ${total_pv:,.2f} ===")
        for nro, c in sorted(comprobantes, key=lambda x: x[1]["fecha"]):
            print(f"  {c['fecha'][:10]}  {c['tipo']} {nro}  {c['vendedor']:<25} {c['cliente']:<20} ${c['total']:>12,.2f}  ({c['lineas']} líneas)")
        print()
