#!/usr/bin/env python3
"""Cuándo volver a pedir cada producto y cuánto. Hecho por OPR Solutions, licencia MIT."""
import argparse
import math
import sys
from collections import defaultdict
from datetime import date, timedelta

from opr_datos import (AVISO_FECHAS, CANTIDAD, FECHA, PRODUCTO, Problema, cargar, correr, fechas, hoja, leer_total,
                       libro_nuevo, llano, notas)

EXISTENCIAS = {
    "producto": PRODUCTO,
    "existencia": ["existencia", "existencias", "stock", "piezas", "tengo", "quedan", "inventario", "cantidad", "hay"],
    "entrega": ["dias de entrega", "dias entrega", "entrega", "tarda", "dias que tarda", "lead time", "tiempo de entrega"],
    "camino": ["en camino", "pedido pendiente", "por llegar", "ya pedido", "camino"],
    "minimo": ["compra minima", "minimo de compra", "pedido minimo", "minimo"],
    "costo": ["costo", "costo unitario", "me cuesta", "cuesta", "precio de compra"],
    "multiplo": ["piezas por caja", "por caja", "multiplo", "caja de"],
}


def arriba(n, multiplo):
    return math.ceil(n / multiplo - 1e-9) * multiplo


def revisar(a):
    ventas, _ = cargar(a.ventas, {"fecha": FECHA, "producto": PRODUCTO, "cantidad": CANTIDAD},
                       ["fecha", "producto", "cantidad"])
    ventas, sin_fecha, duda = fechas(ventas, a.orden)
    if not ventas:
        raise Problema("Encontré las columnas, pero ninguna venta con fecha.")
    avisos = [AVISO_FECHAS] if duda else []
    if sin_fecha:
        avisos.append(f"Ventas fuera de la cuenta porque no se entiende la fecha: {sin_fecha}.")
    por_dia, sin_cantidad = defaultdict(lambda: defaultdict(float)), 0
    for v in ventas:
        n = leer_total(v["cantidad"])
        if n is None:
            sin_cantidad += 1
        elif llano(v["producto"]):
            por_dia[llano(v["producto"])][v["fecha"]] += n
    if sin_cantidad:
        avisos.append(f"Ventas sin cantidad legible, que no se contaron: {sin_cantidad}.")
    ultima = max(v["fecha"] for v in ventas)
    hoy = date.fromisoformat(a.hoy) if a.hoy else ultima
    primera = max(min(v["fecha"] for v in ventas), ultima - timedelta(days=a.historia - 1))
    dias = (ultima - primera).days + 1

    sin_convertir = []
    productos, faltan_dias, sin_ventas = [], [], []
    renglones, _ = cargar(a.existencias, EXISTENCIAS, ["producto", "existencia"])
    for r in renglones:
        clave, nombre = llano(r["producto"]), str(r["producto"] or "").strip()
        if not clave:
            continue
        tengo, entrega = leer_total(r["existencia"]), leer_total(r.get("entrega")) or a.entrega
        if tengo is None:
            avisos.append(f"{nombre}: no se lee cuánto tienes.")
            continue
        if not entrega:
            faltan_dias.append(nombre)
            continue
        serie = [max(por_dia[clave].get(primera + timedelta(days=i), 0), 0) for i in range(dias)] \
            if clave in por_dia else []
        if not sum(serie):
            antes = [v["fecha"] for v in ventas if llano(v["producto"]) == clave]
            sin_ventas.append({"producto": nombre, "ultima_venta": str(max(antes)) if antes else None})
            continue
        inicio = next(i for i, x in enumerate(serie) if x)  # un producto nuevo no arrastra días en los que no existía
        serie = serie[inicio:]
        L, diario = math.ceil(entrega), sum(serie) / len(serie)
        ventanas = [sum(serie[i:i + L]) for i in range(max(len(serie) - L + 1, 1))]
        costo = leer_total(r.get("costo"))
        pocos = len(serie) < 3 * L or len(serie) < 28
        # con poca historia se usa el mejor día por los días de entrega, que es más precavido
        punto = math.ceil(max(serie) * L if len(serie) < L else max(max(ventanas), diario * L))
        camino = leer_total(r.get("camino")) or 0
        cuento = tengo + camino
        faltan = (cuento - punto) / diario
        pedir = 0
        if faltan <= 7:
            minimo = leer_total(r.get("minimo")) or 0
            if "$" in str(r.get("minimo") or ""):  # mínimo de compra en pesos, no en piezas
                if costo:
                    minimo = math.ceil(minimo / costo)
                else:
                    sin_convertir.append(nombre)
                    minimo = 0
            pedir = max(punto + diario * a.cubrir - cuento, minimo, 1)
            pedir = int(arriba(pedir, leer_total(r.get("multiplo")) or 1))
        productos.append({
            "producto": nombre, "estado": "pide ya" if faltan <= 0 else "pide esta semana" if faltan <= 7 else "vas bien",
            "tienes": tengo, "en_camino": camino, "pide_cuando_te_queden": punto, "cuanto_pedir": pedir,
            "vendes_al_dia": round(diario, 2), "lo_mas_que_vendiste_mientras_llega": math.ceil(max(ventanas)),
            "tarda_en_llegar": L, "te_alcanza_para_dias": round(tengo / diario),
            "se_acaba_antes_de_que_llegue": tengo / diario < L and not camino,
            "te_toca_pedir_el": str(hoy + timedelta(days=max(int(faltan), 0))), "poca_historia": pocos,
            "cuesta_el_pedido": round(pedir * costo, 2) if costo is not None else None})
    if not productos and not faltan_dias:
        raise Problema("Ningún producto de tus existencias aparece en tus ventas. Revisa que se llamen igual en los dos.")
    orden = {"pide ya": 0, "pide esta semana": 1, "vas bien": 2}
    productos.sort(key=lambda p: (orden[p["estado"]], p["te_alcanza_para_dias"]))
    en_lista = {llano(r["producto"]) for r in renglones}
    return {"desde": str(primera), "hasta": str(ultima), "contado_al": str(hoy), "cubre_dias": a.cubrir,
            "productos": productos, "falta_saber_cuanto_tarda_el_proveedor": faltan_dias,
            "minimo_en_pesos_sin_revisar": sin_convertir,
            "sin_ventas_en_estos_dias": sin_ventas,
            "cuesta_pedir_todo": round(sum(p["cuesta_el_pedido"] for p in productos), 2)
            if all(p["cuesta_el_pedido"] is not None for p in productos) else None,
            "se_vende_pero_no_esta_en_existencias": sorted({str(v["producto"]).strip() for v in ventas
                                                          if llano(v["producto"]) and llano(v["producto"]) not in en_lista})[:30],
            "avisos": avisos}


def excel(r, ruta):
    b = libro_nuevo()
    hoja(b, "Qué pedir", "Qué pedir", f"Con lo que tenías al {r['contado_al']}.",
         [("Producto", 30, None), ("Qué hacer", 18, None), ("Cuánto pedir", 13, "#,##0"), ("Tienes", 10, "#,##0"),
          ("En camino", 11, "#,##0"), ("Pide cuando te queden", 15, "#,##0"), ("Vendes al día", 12, "0.0"),
          ("Tarda en llegar (días)", 14, "0"), ("Te toca pedir el", 14, "dd/mm/yyyy")],
         [(p["producto"], p["estado"], p["cuanto_pedir"], p["tienes"], p["en_camino"], p["pide_cuando_te_queden"],
           p["vendes_al_dia"], p["tarda_en_llegar"], date.fromisoformat(p["te_toca_pedir_el"])) for p in r["productos"]])
    notas(b, [f"Ventas del {r['desde']} al {r['hasta']}.",
              "Pide cuando te queden: lo más que vendiste en los días que tarda en llegar tu proveedor.",
              f"Cuánto pedir: lo que falta para llegar a ese punto más {r['cubre_dias']} días de venta normal, "
              "redondeado a cajas y a la compra mínima si las diste.",
              "Si un producto se te acabó, tus ventas se ven más bajas de lo que la gente quería comprar. Súbele.",
              *r["avisos"]])
    b.save(ruta)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="que", required=True)
    v = s.add_parser("revisar", help="con archivos de ventas y existencias")
    v.add_argument("ventas")
    v.add_argument("existencias")
    v.add_argument("--entrega", type=float, help="días que tarda el proveedor, si el archivo no lo dice")
    v.add_argument("--cubrir", type=int, default=30, help="para cuántos días comprar")
    v.add_argument("--historia", type=int, default=120, help="cuántos días recientes de ventas usar")
    v.add_argument("--hoy")
    v.add_argument("--orden", choices=["dma", "mda"])
    v.add_argument("--excel")
    r = s.add_parser("rapida", help="un producto, sin archivos")
    r.add_argument("--buen-dia", type=float, required=True, help="lo que vendes en un buen día")
    r.add_argument("--tarda", type=float, required=True, help="lo más que se tarda el proveedor")
    t = s.add_parser("temporada", help="cuánto pedir para una fecha fuerte")
    t.add_argument("--vendido", type=float, required=True, help="lo que vendiste en esa temporada el año pasado")
    t.add_argument("--crecimiento", type=float, default=0, help="por ciento que has crecido")
    t.add_argument("--tengo", type=float, default=0)
    t.add_argument("--dias-con-producto", type=float, help="si se acabó: cuántos días sí hubo")
    t.add_argument("--dias-temporada", type=float, help="cuántos días dura la temporada")
    a = p.parse_args()

    def principal():
        if a.que == "rapida":
            if min(a.buen_dia, a.tarda) <= 0:
                raise Problema("Los dos números tienen que ser mayores que cero.")
            return {"pide_cuando_te_queden": math.ceil(a.buen_dia * a.tarda)}
        if a.que == "temporada":
            base = a.vendido
            if a.dias_con_producto and a.dias_temporada:
                if not 0 < a.dias_con_producto <= a.dias_temporada:
                    raise Problema("Los días con producto no pueden ser más que los de la temporada.")
                base = a.vendido / a.dias_con_producto * a.dias_temporada
            te_piden = base * (1 + a.crecimiento / 100)
            return {"te_van_a_pedir": round(te_piden), "ya_tienes": a.tengo,
                    "pide": max(math.ceil(te_piden - a.tengo - 1e-9), 0),
                    "ajustado_porque_se_acabo": base != a.vendido}
        r = revisar(a)
        if a.excel:
            excel(r, a.excel)
        return r
    return correr(principal)


if __name__ == "__main__":
    sys.exit(main())
