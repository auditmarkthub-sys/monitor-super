"""Pruebas con respuestas reales (recortadas) de Plaza Vea y Tottus."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor import config
from monitor.fuente_vtex import FuenteVTEX
from monitor.fuente_tottus import FuenteTottus
from monitor.modelo import esta_en_oferta, tiene_tarjeta, tiene_algo

AQUI = os.path.join(os.path.dirname(__file__), "fixtures")

pv = FuenteVTEX(config.PLAZA_VEA)
prods = json.load(open(os.path.join(AQUI, "plazavea_productos.json")))
filas = [f for p in prods for f in pv.leer_producto(p, "Carnes, Aves y Pescados")]
por = {f["nombre"]: f for f in filas}
g = por["Gallina sin Menudencia SADIA x Kg"]
assert g["precio_web"] == 7.5 and g["precio_regular"] == 9.9 and esta_en_oferta(g)
assert g["subcategoria"] == "Pavo, Pavita y Otras Aves"
p = por["Pollada Criolla REDONDOS Empaque 780g"]
assert p["precio_tarjeta"] == 12.4, p  # lo que muestra la web: Tarjeta S/ 12.40
assert tiene_tarjeta(p) and p["tarjeta"] == "Tarjeta oh!"
b = por["Bisteck EL BUEN CORTE x kg"]
assert not tiene_algo(b) and b["precio_tarjeta"] == ""

to = FuenteTottus(config.TOTTUS)
lst = json.load(open(os.path.join(AQUI, "tottus_listing.json")))["data"]["results"]
tf = {f["nombre"]: f for f in (to.leer_producto(x, "Carnes", "Carnes") for x in lst)}
po = tf["Pollo Entero Trozado Redondos x Kg"]
assert (po["precio_regular"], po["precio_web"], po["precio_tarjeta"]) == (11.5, 9.9, 8.9)
at = tf["Filete de Atún Primor Lata 140 g"]
assert at["promo"] == "2x S/10" and tiene_algo(at) and not esta_en_oferta(at)
oreo = tf["Galleta Oreo Vainilla Golden Empaque 108 g"]
assert not esta_en_oferta(oreo)  # 2.99 vs 3.00 es ruido, no oferta
print("OK: lectura de Plaza Vea y Tottus correcta")
for f in filas + list(tf.values()):
    print(f"  {f['super']:9} {f['nombre'][:38]:38} reg {f['precio_regular']:>6} web {f['precio_web']:>6} tarj {str(f['precio_tarjeta']):>6} {f['promo']}")
