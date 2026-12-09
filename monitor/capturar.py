"""Captura diaria: revisa los 3 supermercados y actualiza los datos del panel.

Uso:  python -m monitor.capturar            (los tres)
      python -m monitor.capturar --solo Metro
"""

import argparse
import csv
import gzip
import json
import logging
import os
import statistics
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from . import config
from .fuente_tottus import FuenteTottus
from .fuente_vtex import FuenteVTEX
from .modelo import COLUMNAS, esta_en_oferta, tiene_algo, tiene_tarjeta

log = logging.getLogger("monitor")

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(RAIZ, "docs", "data")          # lo que lee el panel
PRIVADO = os.path.join(RAIZ, "data")               # estado interno
DIAS_OFERTAS = 90                                 # días de detalle guardados
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

COL_RESUMEN = [
    "fecha", "dia_semana", "super", "categoria", "productos", "en_oferta",
    "pct_oferta", "dscto_prom", "con_tarjeta", "dscto_tarjeta_prom",
    "promos_multi", "con_rebaja", "nuevas_ofertas",
]
COL_HIST = ["fecha", "super", "sku", "nombre", "categoria",
            "precio_regular", "precio_web", "precio_tarjeta", "promo"]


def fuentes():
    return {
        "Plaza Vea": lambda: FuenteVTEX(config.PLAZA_VEA),
        "Metro": lambda: FuenteVTEX(config.METRO),
        "Tottus": lambda: FuenteTottus(config.TOTTUS),
    }


# ---------------------------------------------------------------- archivos
def leer_csv(ruta):
    if not os.path.exists(ruta):
        return []
    abrir = gzip.open if ruta.endswith(".gz") else open
    with abrir(ruta, "rt", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def escribir_csv(ruta, filas, columnas):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    abrir = gzip.open if ruta.endswith(".gz") else open
    with abrir(ruta, "wt", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columnas, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)


def agregar_csv(ruta, filas, columnas):
    nuevo = not os.path.exists(ruta)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columnas, extrasaction="ignore")
        if nuevo:
            w.writeheader()
        w.writerows(filas)


CAJONES = 16


def archivo_historial(super_, sku):
    """Mismo cálculo que hace el panel en JavaScript."""
    cajon = sum(ord(c) for c in str(sku)) % CAJONES
    slug = super_.lower().replace(" ", "")
    return f"{slug}_{cajon:02d}.csv"


# ---------------------------------------------------------------- cálculos
def _promedio(valores):
    return round(statistics.mean(valores) * 100, 1) if valores else 0.0


def resumir(fecha, super_, filas, estado_previo):
    """Una fila de resumen por categoría + 'Todas'."""
    dia = DIAS[datetime.strptime(fecha, "%Y-%m-%d").weekday()]
    grupos = {"Todas": filas}
    for f in filas:
        grupos.setdefault(f["categoria"], []).append(f)
    salida = []
    for cat, g in sorted(grupos.items()):
        ofertas = [f for f in g if esta_en_oferta(f)]
        tarjeta = [f for f in g if tiene_tarjeta(f)]
        if estado_previo is None:
            nuevas = ""  # primer día: no hay con qué comparar
        else:
            nuevas = sum(
                1 for f in ofertas
                if not (estado_previo.get(f["sku"], {}).get("en_oferta") == "1")
            )
        salida.append({
            "fecha": fecha, "dia_semana": dia, "super": super_,
            "categoria": cat, "productos": len(g), "en_oferta": len(ofertas),
            "pct_oferta": round(100 * len(ofertas) / len(g), 1) if g else 0,
            "dscto_prom": _promedio([float(f["dscto_web"]) for f in ofertas]),
            "con_tarjeta": len(tarjeta),
            "dscto_tarjeta_prom": _promedio([float(f["dscto_tarjeta"]) for f in tarjeta]),
            "promos_multi": sum(1 for f in g if f["promo"]),
            "con_rebaja": sum(1 for f in g if tiene_algo(f)),
            "nuevas_ofertas": nuevas,
        })
    return salida


def cambios(fecha, filas, previo):
    """Filas de historial: solo productos nuevos o con precio distinto."""
    out = []
    for f in filas:
        antes = previo.get(f["sku"]) if previo else None
        clave = (str(f["precio_regular"]), str(f["precio_web"]),
                 str(f["precio_tarjeta"]), f["promo"])
        if antes and (antes["precio_regular"], antes["precio_web"],
                      antes["precio_tarjeta"], antes["promo"]) == clave:
            continue
        out.append({"fecha": fecha, **{k: f[k] for k in COL_HIST if k != "fecha"}})
    return out


# ---------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo", help="Plaza Vea, Metro o Tottus")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    ahora = datetime.now(ZoneInfo(config.ZONA_HORARIA))
    fecha = ahora.strftime("%Y-%m-%d")
    ruta_estado = os.path.join(WEB, "estado.json")
    estado = json.load(open(ruta_estado, encoding="utf-8")) \
        if os.path.exists(ruta_estado) else {"supers": {}}

    ruta_precios = os.path.join(PRIVADO, "ultimo_precio.csv.gz")
    ultimo = {}
    for f in leer_csv(ruta_precios):
        ultimo.setdefault(f["super"], {})[f["sku"]] = f

    todas, resumen_hoy, hist_hoy, exitos = [], [], [], 0
    for nombre, crear in fuentes().items():
        if args.solo and args.solo.lower() != nombre.lower():
            continue
        inicio = time.time()
        fuente = crear()
        try:
            filas = fuente.capturar()
            if len(filas) < 50:
                raise RuntimeError(f"solo {len(filas)} productos (¿bloqueo?)")
        except Exception as e:
            log.error("%s FALLÓ: %s", nombre, e)
            estado["supers"][nombre] = {
                **estado["supers"].get(nombre, {}),
                "ok": False, "error": str(e)[:300],
                "ultimo_intento": ahora.isoformat(timespec="minutes"),
            }
            continue
        exitos += 1
        previo = ultimo.get(nombre)
        resumen_hoy += resumir(fecha, nombre, filas, previo)
        hist_hoy += cambios(fecha, filas, previo)
        ultimo[nombre] = {
            f["sku"]: {**f, "en_oferta": "1" if esta_en_oferta(f) else "0"}
            for f in filas
        }
        todas += filas
        estado["supers"][nombre] = {
            "ok": True, "error": "", "productos": len(filas),
            "con_rebaja": sum(1 for f in filas if tiene_algo(f)),
            "consultas": fuente.consultas,
            "segundos": round(time.time() - inicio),
            "ultimo_intento": ahora.isoformat(timespec="minutes"),
            "ultima_fecha_ok": fecha,
        }
        log.info("%s OK: %d productos en %ds", nombre, len(filas),
                 time.time() - inicio)

    if not exitos:
        json.dump(estado, open(ruta_estado, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        log.error("Ningún supermercado respondió.")
        sys.exit(1)

    # 1) Detalle de ofertas del día (lo que se ve en la tabla del panel).
    #    Se fusiona con lo ya guardado hoy de los supers que no se corrieron.
    ruta_of = os.path.join(WEB, "ofertas", f"{fecha}.csv")
    capturados = {f["super"] for f in todas}
    ofertas = [f for f in leer_csv(ruta_of) if f["super"] not in capturados]
    ofertas += [{**f, "url": f["url"].split(".pe", 1)[-1]}
                for f in todas if tiene_algo(f)]
    escribir_csv(ruta_of, ofertas, COLUMNAS)

    # 2) Resumen diario (para saber qué día conviene).
    ruta_res = os.path.join(WEB, "resumen.csv")
    hechos = {(r["super"]) for r in resumen_hoy}
    resumen = [r for r in leer_csv(ruta_res)
               if not (r["fecha"] == fecha and r["super"] in hechos)]
    resumen += resumen_hoy
    resumen.sort(key=lambda r: (r["fecha"], r["super"], r["categoria"]))
    escribir_csv(ruta_res, resumen, COL_RESUMEN)

    # 3) Historial de cambios de precio: carpeta por mes, archivo por
    #    super y "cajón" (así el panel solo baja un archivo pequeño).
    grupos = {}
    for h in hist_hoy:
        grupos.setdefault(archivo_historial(h["super"], h["sku"]), []).append(h)
    for nombre, filas_h in grupos.items():
        agregar_csv(os.path.join(WEB, "historial", fecha[:7], nombre),
                    filas_h, COL_HIST)

    # 4) Último precio conocido (para comparar mañana).
    plano = [f for por_sku in ultimo.values() for f in por_sku.values()]
    escribir_csv(ruta_precios, plano, COLUMNAS + ["en_oferta"])

    # 5) Limpieza de detalle antiguo e índice para el panel.
    carpeta = os.path.join(WEB, "ofertas")
    limite = (ahora - timedelta(days=DIAS_OFERTAS)).strftime("%Y-%m-%d")
    for nombre in os.listdir(carpeta):
        if nombre.endswith(".csv") and nombre[:10] < limite:
            os.remove(os.path.join(carpeta, nombre))
    estado["ultima_fecha"] = fecha
    estado["actualizado"] = ahora.isoformat(timespec="minutes")
    estado["fechas_ofertas"] = sorted(
        n[:10] for n in os.listdir(carpeta) if n.endswith(".csv"))
    carpeta_h = os.path.join(WEB, "historial")
    estado["meses_historial"] = sorted(
        n for n in os.listdir(carpeta_h)
        if os.path.isdir(os.path.join(carpeta_h, n))) if os.path.isdir(carpeta_h) else []
    json.dump(estado, open(ruta_estado, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    log.info("Listo: %d productos, %d con rebaja hoy.", len(todas), len(ofertas))


if __name__ == "__main__":
    main()
