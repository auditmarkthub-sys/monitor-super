"""Lector de precios de Tottus (plataforma Falabella) con ubicación Cajamarca."""

import logging
import math
import time

import requests

from .config import CABECERAS, PAUSA
from .modelo import hacer_fila

log = logging.getLogger(__name__)


class FuenteTottus:
    def __init__(self, conf, sesion=None):
        self.conf = conf
        self.nombre = conf["nombre"]
        self.base = conf["base"]
        self.s = sesion or requests.Session()
        self.s.headers.update(CABECERAS)
        self.s.headers["Referer"] = self.base + "/tottus-pe"
        self.ubicacion = dict(conf["respaldo"])
        self.consultas = 0

    def _get(self, ruta, params=None, intentos=4):
        for i in range(intentos):
            try:
                r = self.s.get(self.base + ruta, params=params, timeout=40)
                self.consultas += 1
                if r.status_code == 200:
                    time.sleep(PAUSA)
                    return r.json()
                log.warning("Tottus %s -> HTTP %s", ruta, r.status_code)
            except (requests.RequestException, ValueError) as e:
                log.warning("Tottus %s -> %s", ruta, e)
            time.sleep(3 * (i + 1))
        raise RuntimeError(f"Tottus no respondió {ruta}")

    def _fijar_ubicacion(self):
        try:
            # visita la portada para obtener cookies, como un navegador
            self.s.get(self.base + "/tottus-pe", timeout=40)
            datos = self._get("/s/geo/v2/districts/pe", {
                "statePoliticalId": self.conf["departamento_id"],
                "countyPoliticalId": self.conf["provincia_id"],
            })
            lista = datos.get("data", datos) if isinstance(datos, dict) else datos
            for d in lista or []:
                if str(d.get("name", "")).upper() == self.conf["distrito_nombre"]:
                    self.ubicacion = {
                        "politicalId": d["politicalId"],
                        "priceGroupId": str(d["priceGroupId"]),
                        "zones": d["zones"],
                    }
                    log.info("Tottus: ubicación Cajamarca, grupo de precios %s",
                             d["priceGroupId"])
                    return
            log.warning("Tottus: no se encontró el distrito; uso respaldo")
        except Exception as e:
            log.warning("Tottus: ubicación por respaldo (%s)", e)

    def _pagina(self, cat_id, cat_nombre, pagina):
        u = self.ubicacion
        datos = self._get("/s/browse/v1/listing/pe", {
            "page": pagina,
            "categoryId": cat_id,
            "categoryName": cat_nombre,
            "pgid": u["priceGroupId"],
            "pid": u["politicalId"],
            "zones": ",".join(u["zones"]),
            "channel": "web",
            "site": "to_com",
        })
        return datos.get("data", {})

    def capturar(self):
        self._fijar_ubicacion()
        filas, vistos = [], set()
        for cat_id, (cat_nombre, comun) in self.conf["categorias"].items():
            primera = self._pagina(cat_id, cat_nombre, 1)
            pag = primera.get("pagination") or {}
            total = int(pag.get("count") or 0)
            por_pag = int(pag.get("perPage") or 48)
            paginas = max(1, math.ceil(total / por_pag))
            for n in range(1, paginas + 1):
                datos = primera if n == 1 else self._pagina(cat_id, cat_nombre, n)
                resultados = datos.get("results") or []
                if not resultados:
                    break
                for prod in resultados:
                    fila = self.leer_producto(prod, comun, cat_nombre.replace('-', ' '))
                    if fila and fila["sku"] not in vistos:
                        vistos.add(fila["sku"])
                        filas.append(fila)
            log.info("Tottus: %s listo (%d productos acumulados)",
                     cat_nombre, len(filas))
        return filas

    def leer_producto(self, p, comun, sub=""):
        precios = {}
        for pr in p.get("prices") or []:
            valores = pr.get("price") or []
            if valores:
                precios[pr.get("type")] = valores[0]
        web = (precios.get("internetPrice") or precios.get("eventPrice")
               or precios.get("normalPrice"))
        regular = precios.get("normalPrice") or web
        promo = ""
        for b in p.get("multipurposeBadges") or []:
            etiqueta = str(b.get("label") or "")
            if etiqueta:
                promo = etiqueta.replace("Agregar", "").strip()
                break
        med = p.get("measurements") or {}
        return hacer_fila(
            self.nombre, p.get("skuId") or p.get("productId"),
            p.get("displayName"), p.get("brand"), comun,
            sub, med.get("format") or med.get("unit"),
            regular, web, precios.get("cmrPrice"),
            self.conf.get("tarjeta"), promo, True, p.get("url"),
        )
