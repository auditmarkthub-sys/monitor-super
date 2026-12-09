"""Lector de precios para webs VTEX: Plaza Vea y Metro."""

import logging
import time

import requests

from .config import CABECERAS, PAUSA
from .modelo import hacer_fila

log = logging.getLogger(__name__)

POR_PAGINA = 50          # máximo que permite VTEX por consulta
TOPE_VTEX = 2500         # VTEX no deja pasar de este índice en una búsqueda


class FuenteVTEX:
    def __init__(self, conf, sesion=None):
        self.conf = conf
        self.nombre = conf["nombre"]
        self.base = conf["base"]
        self.s = sesion or requests.Session()
        self.s.headers.update(CABECERAS)
        self.params = dict(conf.get("parametros", {}))
        self.consultas = 0
        # Solo productos vendidos por el propio super (no marketplace)
        self.filtro_vendedor = conf.get("vendedor", "1")

    def _fq(self, ruta):
        fq = [f"C:{ruta}"]
        if self.filtro_vendedor:
            fq.append(f"sellerId:{self.filtro_vendedor}")
        return fq

    # -- red -------------------------------------------------------------
    def _get(self, ruta, params=None, intentos=4):
        url = self.base + ruta
        p = dict(self.params)
        p.update(params or {})
        for i in range(intentos):
            try:
                r = self.s.get(url, params=p, timeout=40)
                self.consultas += 1
                if r.status_code in (200, 206):
                    time.sleep(PAUSA)
                    return r.json()
                if r.status_code == 404:
                    return []
                log.warning("%s %s -> HTTP %s", self.nombre, ruta, r.status_code)
            except (requests.RequestException, ValueError) as e:
                log.warning("%s %s -> %s", self.nombre, ruta, e)
            time.sleep(3 * (i + 1))
        raise RuntimeError(f"{self.nombre}: no respondió {ruta}")

    def _region(self):
        cp = self.conf.get("codigo_postal")
        if not cp:
            return
        try:
            datos = self._get("/api/checkout/pub/regions",
                              {"country": "PER", "postalCode": cp})
            if datos and datos[0].get("id"):
                self.params["regionId"] = datos[0]["id"]
                log.info("%s: región %s fijada", self.nombre, cp)
        except Exception as e:  # la región es opcional
            log.warning("%s: no se pudo fijar región (%s)", self.nombre, e)

    # -- recorrido ------------------------------------------------------
    def _rutas(self):
        """Devuelve (ruta_fq, categoria_comun) cuidando el tope de VTEX."""
        arbol = self._get("/api/catalog_system/pub/category/tree/3")
        por_id = {n["id"]: n for n in arbol}
        rutas = []
        for raiz_id, comun in self.conf["categorias"].items():
            raiz = por_id.get(raiz_id)
            if not raiz:
                log.warning("%s: categoría %s ya no existe", self.nombre, raiz_id)
                continue
            hijos = raiz.get("children") or []
            if not hijos:
                rutas.append((f"/{raiz_id}/", comun, None))
            for h in hijos:
                rutas.append((f"/{raiz_id}/{h['id']}/", comun, h))
        return rutas

    def _total(self, fq):
        url = self.base + "/api/catalog_system/pub/products/search"
        p = dict(self.params)
        p.update({"fq": self._fq(fq), "_from": 0, "_to": 0})
        r = self.s.get(url, params=p, timeout=40)
        self.consultas += 1
        rango = r.headers.get("resources", "0-0/0")
        try:
            return int(rango.split("/")[-1])
        except ValueError:
            return 0

    def _productos(self, fq):
        desde = 0
        while desde < TOPE_VTEX:
            hasta = min(desde + POR_PAGINA - 1, TOPE_VTEX - 1)
            lote = self._get("/api/catalog_system/pub/products/search",
                             {"fq": self._fq(fq), "_from": desde, "_to": hasta})
            if not lote:
                break
            yield from lote
            if len(lote) < (hasta - desde + 1):
                break
            desde = hasta + 1

    def capturar(self):
        self._region()
        filas, vistos = [], set()
        for fq, comun, nodo in self._rutas():
            pendientes = [(fq, nodo)]
            while pendientes:
                ruta, n = pendientes.pop()
                if n and n.get("children") and self._total(ruta) > TOPE_VTEX:
                    pendientes += [(f"{ruta}{c['id']}/", c) for c in n["children"]]
                    continue
                for prod in self._productos(ruta):
                    for fila in self.leer_producto(prod, comun):
                        clave = fila["sku"]
                        if clave not in vistos:
                            vistos.add(clave)
                            filas.append(fila)
            log.info("%s: %s listo (%d productos acumulados)",
                     self.nombre, fq, len(filas))
        return filas

    # -- lectura de un producto ---------------------------------------------
    def leer_producto(self, p, comun):
        cats = p.get("categories") or [""]
        partes = [x for x in cats[0].split("/") if x]
        sub = partes[1] if len(partes) > 1 else (partes[0] if partes else "")
        for item in p.get("items", []):
            vend = self._vendedor(item.get("sellers", []))
            if not vend:
                continue
            of = vend.get("commertialOffer", {})
            precio = of.get("Price") or 0
            regular = max(of.get("ListPrice") or 0,
                          of.get("PriceWithoutDiscount") or 0, precio)
            tarjeta, nombre_t = self._precio_tarjeta(of, regular, precio)
            fila = hacer_fila(
                self.nombre, item.get("itemId"), p.get("productName"),
                p.get("brand"), comun, sub, item.get("measurementUnit"),
                regular, precio, tarjeta, nombre_t, "",
                (of.get("AvailableQuantity") or 0) > 0, p.get("link"),
            )
            if fila:
                yield fila

    @staticmethod
    def _vendedor(vendedores):
        if not vendedores:
            return None
        for v in vendedores:
            if v.get("sellerId") == "1":
                return v
        for v in vendedores:
            if (v.get("commertialOffer", {}).get("AvailableQuantity") or 0) > 0:
                return v
        return vendedores[0]

    def _precio_tarjeta(self, oferta, regular, precio):
        """Las promos con tarjeta vienen como 'S/ X de descuento sobre el
        precio regular' (verificado: Plaza Vea 16.50 - 4.10 = 12.40)."""
        mejor, nombre = None, ""
        for t in oferta.get("PromotionTeasers") or []:
            for ef in (t.get("Effects") or {}).get("Parameters") or []:
                if ef.get("Name") != "PromotionalPriceTableItemsDiscount":
                    continue
                try:
                    d = float(ef.get("Value"))
                except (TypeError, ValueError):
                    continue
                cand = round(regular - d, 2)
                if 0 < cand < precio and (mejor is None or cand < mejor):
                    mejor, nombre = cand, t.get("Name", "")
        if mejor is None:
            return None, ""
        return mejor, self.conf.get("tarjeta") or nombre
