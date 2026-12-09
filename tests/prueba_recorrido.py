"""Simula la red para probar el recorrido completo (árbol, páginas, región)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor import config, fuente_vtex, fuente_tottus
fuente_vtex.PAUSA = fuente_tottus.PAUSA = 0
AQUI = os.path.join(os.path.dirname(__file__), "fixtures")
BASE = json.load(open(os.path.join(AQUI, "plazavea_productos.json")))

class R:
    def __init__(s, data, status=200, headers=None): s.d=data; s.status_code=status; s.headers=headers or {}
    def json(s): return s.d

def prod(i):
    p = json.loads(json.dumps(BASE[i % 3])); p["items"][0]["itemId"] = str(1000 + i); return p

class SesionVTEX:
    headers = {}
    def __init__(s): s.llamadas = []
    def get(s, url, params=None, timeout=None):
        s.llamadas.append((url, params))
        if url.endswith("/regions"): return R([{"id": "v2.REGION"}])
        if url.endswith("/tree/3"):
            return R([{"id": 1700, "children": [{"id": 1, "children": [{"id": 11}, {"id": 12}]}, {"id": 2, "children": []}]}])
        assert "sellerId:1" in params["fq"] and params.get("regionId") == "v2.REGION", params
        ruta = params["fq"][0]
        total = {"C:/1700/1/": 3000, "C:/1700/1/11/": 120, "C:/1700/1/12/": 7, "C:/1700/2/": 60}[ruta]
        if params["_to"] == 0 and params["_from"] == 0: return R([prod(0)], 206, {"resources": f"0-0/{total}"})
        a, b = params["_from"], min(params["_to"], total - 1)
        off = {"C:/1700/1/11/": 0, "C:/1700/1/12/": 500, "C:/1700/2/": 900, "C:/1700/1/": 0}[ruta]
        return R([prod(off + i) for i in range(a, b + 1)] if a < total else [], 206)

conf = dict(config.METRO, categorias={1700: "Abarrotes"})
f = fuente_vtex.FuenteVTEX(conf, SesionVTEX())
filas = f.capturar()
assert len(filas) == 120 + 7 + 60, len(filas)
print("VTEX OK:", len(filas), "productos,", f.consultas, "consultas (subdividió la categoría de 3000)")

class SesionTottus:
    headers = {}
    def get(s, url, params=None, timeout=None):
        if url.endswith("/tottus-pe"): return R({})
        if "/districts/" in url:
            return R({"data": [{"name": "CAJAMARCA", "politicalId": "PID", "priceGroupId": 24, "zones": ["Z1", "Z2"]}]})
        assert params["pgid"] == "24" and params["pid"] == "PID" and params["zones"] == "Z1,Z2"
        n, total = params["page"], 100
        base = json.load(open(os.path.join(AQUI, "tottus_listing.json")))["data"]["results"][0]
        res = []
        for i in range((n - 1) * 48, min(n * 48, total)):
            x = dict(base); x["skuId"] = f"{params['categoryId']}-{i}"; res.append(x)
        return R({"data": {"pagination": {"count": total, "perPage": 48}, "results": res}})

t = fuente_tottus.FuenteTottus(dict(config.TOTTUS, categorias={"CATG1": ("Carnes", "Carnes"), "CATG2": ("Lacteos", "Lácteos")}), SesionTottus())
ft = t.capturar()
assert len(ft) == 200, len(ft)
print("Tottus OK:", len(ft), "productos,", t.consultas, "consultas")
