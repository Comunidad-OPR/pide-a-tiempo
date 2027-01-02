#!/usr/bin/env python3
"""Cuándo volver a pedir cada producto y cuánto. Hecho por OPR Solutions, licencia MIT."""
import argparse
import math
import re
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


# La vida útil se busca por encabezado exacto: "Fecha fin de vida útil" o "Vida útil (meses)" no son días que dura
VIDA = {"vida util", "vida util dias", "vida util en dias", "dias de vida", "dias de vida util", "cuanto dura", "cuanto dura dias",
        "dias que dura", "cuantos dias dura", "dura dias", "duracion dias", "caducidad dias", "dias de caducidad"}


def vidas(crudo, avisos):
    """{número de renglón: valor de su columna de vida útil}, en la tabla que escogió `cargar`."""
    titulos = crudo["encabezado"]
    enc = [llano(c) for c in titulos]
    col = next((j for j, e in enumerate(enc) if e in VIDA), None)
    if col is None:
        for j, e in enumerate(enc):
            if re.search(r"\b(vida|dura|duracion|caducidad|caduca)\b", e):
                avisos.append(f"No usé la columna «{titulos[j]}». Si dice cuánto dura cada cosa, llámala «Vida útil» y escribe días.")
        return {}
    return {n: f[col] for n, f in enumerate(crudo["filas"], 1) if len(f) > col}


def los_dias(n):
    return "el 1 día" if n == 1 else f"los {n} días"


def dias_de_vida(v):
    """Un número de días, o None si no se entiende (una fecha, "6 meses" o "5 a 7" no se adivinan)."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        n = v
    else:
        m = re.fullmatch(r"\s*(\d+(?:[.,]\d{1,2})?)\s*(?:d[ií]as?)?\s*", str(v), re.I)  # "1,095" no se adivina
        n = float(m[1].replace(",", ".")) if m else 0
    return int(n) if n >= 1 else None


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
    crudo = {}
    renglones, _ = cargar(a.existencias, EXISTENCIAS, ["producto", "existencia"], crudo=crudo)
    duran = vidas(crudo, avisos)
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
        # lo que se echa a perder no se compra para más días de los que dura, y lo que sobra de eso no cuenta como existencia
        anotado, dura, tope = duran.get(r["_renglon"]), None, None
        if anotado not in (None, "") and str(anotado).strip():
            dura = dias_de_vida(anotado)
            if not dura:
                avisos.append(f"{nombre}: no entendí cuánto dura («{anotado}»). Escríbelo en días, por ejemplo 7.")
        cubre = min(a.cubrir, dura) if dura else a.cubrir
        sirve = cuento
        if dura:
            alcanza_a_vender = math.ceil(diario * dura - 1e-9)
            if tengo > alcanza_a_vender:
                avisos.append(f"{nombre}: tienes más de lo que vendes en {los_dias(dura)} que dura. Puede echarse a perder; sácalo primero.")
            en_mano = min(tengo, alcanza_a_vender)
            sirve = en_mano + camino  # lo que viene llega fresco: cuenta completo contra lo que puedes pedir
            tope = max(math.ceil(diario * dura - camino - max(en_mano - diario * L, 0) - 1e-9), 0)
        faltan = (sirve - punto) / diario
        toca = hoy + timedelta(days=max(int(faltan), 0))
        pedir = 0
        if tope == 0:  # ya está cubierto lo que se alcanza a vender: pedir más sería tirarlo, pero la fecha no se mueve
            hay = f"lo que tienes ({tengo:g}) y lo que viene en camino ({camino:g})" if camino else f"lo que tienes ({tengo:g})"
            luego = f"; vuelve a hacer la cuenta el {toca:%d/%m/%Y}" if toca > hoy and faltan <= 7 else ""
            avisos.append(f"{nombre}: con {hay} cubres lo que vendes en {los_dias(dura)} que dura. No pidas más por ahora{luego}.")
        if faltan <= 7 and tope != 0:
            minimo = leer_total(r.get("minimo")) or 0
            if "$" in str(r.get("minimo") or ""):  # mínimo de compra en pesos, no en piezas
                if costo:
                    minimo = math.ceil(minimo / costo)
                else:
                    sin_convertir.append(nombre)
                    minimo = 0
            falta = punto + diario * cubre - sirve
            if tope is not None:
                falta = min(falta, tope)
            pedir = int(arriba(max(falta, minimo, 1), leer_total(r.get("multiplo")) or 1))
            if tope is not None and pedir > tope:
                avisos.append(f"{nombre}: la caja o la compra mínima te obliga a pedir {pedir}. Es más de lo que necesitas "
                              f"para {los_dias(dura)} que dura. Puede sobrarte.")
        productos.append({
            "producto": nombre, "estado": "pide ya" if faltan <= 0 else "pide esta semana" if faltan <= 7 else "vas bien",
            "tienes": tengo, "en_camino": camino, "pide_cuando_te_queden": punto, "cuanto_pedir": pedir,
            "vendes_al_dia": round(diario, 2), "lo_mas_que_vendiste_mientras_llega": math.ceil(max(ventanas)),
            "tarda_en_llegar": L, "cubre_dias": cubre, "dura_dias": dura, "te_alcanza_para_dias": min(round(tengo / diario), dura) if dura else round(tengo / diario),
            "se_acaba_antes_de_que_llegue": min(tengo / diario, dura or L) < L and not camino,
            "te_toca_pedir_el": str(toca), "poca_historia": pocos,
            "cuesta_el_pedido": round(pedir * costo, 2) if costo is not None else None})
    if not productos and not faltan_dias:
        raise Problema("Ningún producto de tus existencias aparece en tus ventas. Revisa que se llamen igual en los dos.")
    orden = {"pide ya": 0, "pide esta semana": 1, "vas bien": 2}
    productos.sort(key=lambda p: (orden[p["estado"]], p["te_alcanza_para_dias"]))
    en_lista = {llano(r["producto"]) for r in renglones}
    if any(p["cuanto_pedir"] and not p["dura_dias"] for p in productos):
        unidad = "día" if a.cubrir == 1 else "días"
        avisos.insert(0, f"Calculado para {a.cubrir} {unidad}; si algo se echa a perder, dime cuánto dura.")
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
          ("Tarda en llegar (días)", 14, "0"), ("Te toca pedir el", 14, "dd/mm/yyyy"), ("Compra para (días)", 13, "0")],
         [(p["producto"], p["estado"], p["cuanto_pedir"], p["tienes"], p["en_camino"], p["pide_cuando_te_queden"],
           p["vendes_al_dia"], p["tarda_en_llegar"], date.fromisoformat(p["te_toca_pedir_el"]), p["cubre_dias"]) for p in r["productos"]])
    notas(b, [f"Ventas del {r['desde']} al {r['hasta']}.",
              "Pide cuando te queden: lo más que vendiste en los días que tarda en llegar tu proveedor.",
              "Cuánto pedir: lo que falta para llegar a ese punto más los días de venta de la columna Compra para, "
              "redondeado a cajas y a la compra mínima si las diste.",
              *(["En lo que tiene vida útil no se pide más de lo que vendes en esos días, salvo que la caja o la compra mínima obliguen."]
                if any(p["dura_dias"] for p in r["productos"]) else []),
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
