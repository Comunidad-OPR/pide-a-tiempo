#!/usr/bin/env python3
"""Qué lleva más tiempo sin venderse y cuánto dinero hay ahí. Hecho por OPR Solutions, licencia MIT."""
import argparse
import sys
from collections import defaultdict
from datetime import date

from opr_datos import (AVISO_FECHAS, CANTIDAD, FECHA, PRODUCTO, Problema, cargar, correr, fechas, hoja, leer_fecha,
                       leer_total, libro_nuevo, llano, notas, orden_fechas)


def analizar(a):
    ventas, _ = cargar(a.ventas, {"fecha": FECHA, "producto": PRODUCTO, "cantidad": CANTIDAD}, ["fecha", "producto"])
    ventas, malas, duda = fechas(ventas, a.orden)
    if not ventas:
        raise Problema("Encontré las columnas, pero ninguna venta con fecha.")
    exis, cols = cargar(a.existencias, {
        "producto": PRODUCTO, "existencia": ["existencia", "existencias", "stock", "quedan", "tengo", "inventario", "cantidad"],
        "costo": ["costo", "costo unitario", "me costo", "precio de compra", "costo por pieza"],
        "compra": ["ultima compra", "fecha de compra", "comprado", "fecha de entrada", "fecha"]}, ["producto", "existencia"])
    avisos = [AVISO_FECHAS] if duda else []
    if malas:
        avisos.append(f"Ventas fuera de la cuenta porque no se entiende la fecha: {malas}.")
    primera, ultima = min(v["fecha"] for v in ventas), max(v["fecha"] for v in ventas)
    hoy = date.fromisoformat(a.hoy) if a.hoy else ultima
    meses = max((ultima - primera).days + 1, 1) / 30.4
    if meses < 3:
        avisos.append(f"Tus ventas cubren {meses:.1f} meses. Algo que se vende dos veces al año puede verse parado sin estarlo.")
    vendido, ult = defaultdict(float), {}
    for v in ventas:
        k, n = llano(v["producto"]), leer_total(v["cantidad"]) if "cantidad" in v else 1
        if not k or (n is not None and n < 0):
            continue
        vendido[k] += n if n is not None else 1
        ult[k] = max(ult.get(k, v["fecha"]), v["fecha"])
    orden_c, _ = orden_fechas([e.get("compra") for e in exis])
    productos, sin_costo = [], []
    for e in exis:
        k, n = llano(e["producto"]), leer_total(e["existencia"])
        if not k or not n or n <= 0:
            continue
        nombre, costo, compra = str(e["producto"]).strip(), leer_total(e.get("costo")), leer_fecha(e.get("compra"), orden_c)
        if costo is None:
            sin_costo.append(nombre)
        al_mes = vendido[k] / meses
        p = {"producto": nombre, "tienes": n, "costo": costo, "dinero_ahi": round(n * costo, 2) if costo is not None else None,
             "ultima_venta": str(ult[k]) if k in ult else None,
             "dias_sin_venderse": (hoy - ult[k]).days if k in ult else None,
             "sin_ventas_desde": None if k in ult else str(primera),
             "vendes_al_mes": round(al_mes, 1), "te_alcanza_para_meses": round(n / al_mes, 1) if al_mes else None,
             "ultima_compra": str(compra) if compra else None}
        reciente = compra and (hoy - compra).days < a.dias
        quieto = p["dias_sin_venderse"] is None or p["dias_sin_venderse"] >= a.dias
        p["estado"] = "recién comprado" if quieto and reciente else "parado" if quieto else \
            "de más" if p["te_alcanza_para_meses"] > a.meses else "se mueve"
        # de lo que sí se vende, solo sobra lo que pasa de los meses razonables
        p["dinero_de_mas"] = None if costo is None else round(
            (n if p["estado"] == "parado" else max(n - al_mes * a.meses, 0) if p["estado"] == "de más" else 0) * costo, 2)
        productos.append(p)
    if not productos:
        raise Problema("No hay productos con existencia mayor que cero.")
    if not any(llano(p["producto"]) in vendido for p in productos):
        raise Problema("Ningún producto de tus existencias aparece en tus ventas. Revisa que se llamen igual en los dos.")
    if sin_costo:
        avisos.append("Sin costo, así que no cuentan en el dinero: " + ", ".join(sin_costo[:15]) + ".")
    orden = {"parado": 0, "de más": 1, "recién comprado": 2, "se mueve": 3}
    productos.sort(key=lambda p: (orden[p["estado"]], -(p["dinero_de_mas"] or 0), p["producto"]))
    suma = {e: round(sum(p["dinero_de_mas"] or 0 for p in productos if p["estado"] == e)) for e in ("parado", "de más")}
    return {"ventas_desde": str(primera), "ventas_hasta": str(ultima), "contado_al": str(hoy),
            "parado_es": f"{a.dias} días o más sin venderse", "de_mas_es": f"más de {a.meses} meses de venta",
            "dinero_parado": suma["parado"], "dinero_en_lo_que_compraste_de_mas": suma["de más"],
            "dinero_total_en_mercancia": round(sum(p["dinero_ahi"] or 0 for p in productos)),
            "productos": productos, "avisos": avisos}


def excel(r, ruta):
    b = libro_nuevo()
    peso = '"$"#,##0'
    cols = [("Producto", 32, None), ("Estado", 16, None), ("Dinero parado o de más", 16, peso), ("Tienes", 10, "#,##0"),
            ("Te costó cada una", 13, '"$"#,##0.00'), ("Días sin venderse", 12, "0"), ("Vendes al mes", 12, "0.0"),
            ("Te alcanza para (meses)", 14, "0.0"), ("Qué voy a hacer", 30, None)]
    fila = lambda p: (p["producto"], p["estado"], p["dinero_de_mas"], p["tienes"], p["costo"],
                      p["dias_sin_venderse"] if p["dias_sin_venderse"] is not None else "sin ventas",
                      p["vendes_al_mes"], p["te_alcanza_para_meses"], "")
    malos = [p for p in r["productos"] if p["estado"] in ("parado", "de más")]
    hoja(b, "Dinero parado", "Dinero parado", f"Contado al {r['contado_al']}.", cols, map(fila, malos))
    hoja(b, "Todo", "Todo lo que tienes", "Para que compares.", cols, map(fila, r["productos"]))
    notas(b, [f"Ventas del {r['ventas_desde']} al {r['ventas_hasta']}.", f"Parado: {r['parado_es']}.",
              f"De más: tienes {r['de_mas_es']}. Solo se cuenta lo que pasa de ahí.",
              "El dinero es lo que te costó, no lo que vas a recuperar si lo rematas.", *r["avisos"]])
    b.save(ruta)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ventas")
    p.add_argument("existencias")
    p.add_argument("--dias", type=int, default=90, help="desde cuántos días sin venderse cuenta como parado")
    p.add_argument("--meses", type=float, default=4, help="desde cuántos meses de venta es de más")
    p.add_argument("--hoy")
    p.add_argument("--orden", choices=["dma", "mda"])
    p.add_argument("--excel")
    a = p.parse_args()

    def principal():
        r = analizar(a)
        if a.excel:
            excel(r, a.excel)
        return r
    return correr(principal)


if __name__ == "__main__":
    sys.exit(main())
