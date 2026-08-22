"""
Chequea si ID_GVA23 corresponde al punto de venta embebido en
NRO_COMPROBANTE (los dígitos después de la letra), o a otra cosa
(ej. vendedor).
"""
import re
from collections import defaultdict
from resumen_por_punto_venta import traer_todo

filas = traer_todo("01/07/2026", "31/07/2026")

pv_por_gva23 = defaultdict(set)
vendedor_por_gva23 = defaultdict(set)

for f in filas:
    m = re.match(r"^([A-Z])(\d{4})(\d+)$", f["NRO_COMPROBANTE"])
    pv_prefijo = m.group(2) if m else "???"
    gva23 = f["ID_GVA23"]
    pv_por_gva23[gva23].add(pv_prefijo)
    vendedor_por_gva23[gva23].add(f["NOMBRE_VENDEDOR"])

print(f"{'ID_GVA23':<10} {'prefijos PV vistos':<30} {'vendedores vistos'}")
for gva23 in sorted(pv_por_gva23, key=lambda x: (x is None, x)):
    pvs = ", ".join(sorted(pv_por_gva23[gva23]))
    vends = ", ".join(sorted(vendedor_por_gva23[gva23]))
    print(f"{str(gva23):<10} {pvs:<30} {vends}")
