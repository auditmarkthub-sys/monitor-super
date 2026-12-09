"""Formato común de una fila de precio, igual para los tres supermercados."""

# Un producto cuenta como "en oferta" si su precio web está al menos
# 2% por debajo del precio regular (evita ruido de céntimos).
DSCTO_MINIMO = 0.02

COLUMNAS = [
    "super", "sku", "nombre", "marca", "categoria", "subcategoria", "unidad",
    "precio_regular", "precio_web", "precio_tarjeta", "tarjeta",
    "dscto_web", "dscto_tarjeta", "promo", "disponible", "url",
]


def a_numero(valor):
    """Convierte '1,299.90' / '12.9' / 12.9 en float; None si no se puede."""
    if valor is None:
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).replace("S/", "").replace(",", "").strip()
    try:
        return float(texto)
    except ValueError:
        return None


def hacer_fila(super_, sku, nombre, marca, categoria, subcategoria, unidad,
               precio_regular, precio_web, precio_tarjeta, tarjeta, promo,
               disponible, url):
    """Arma la fila y calcula los descuentos. Devuelve None si no hay precio."""
    web = a_numero(precio_web)
    if not web or web <= 0:
        return None
    regular = a_numero(precio_regular) or web
    regular = max(regular, web)
    tarj = a_numero(precio_tarjeta)
    if tarj is not None and not (0 < tarj < web):
        tarj = None
    dscto_web = round(1 - web / regular, 4) if regular else 0.0
    dscto_tarjeta = round(1 - tarj / regular, 4) if tarj else 0.0
    return {
        "super": super_,
        "sku": str(sku),
        "nombre": (nombre or "").strip(),
        "marca": (marca or "").strip(),
        "categoria": categoria,
        "subcategoria": (subcategoria or "").strip(),
        "unidad": (unidad or "").strip(),
        "precio_regular": round(regular, 2),
        "precio_web": round(web, 2),
        "precio_tarjeta": round(tarj, 2) if tarj else "",
        "tarjeta": tarjeta if tarj else "",
        "dscto_web": dscto_web,
        "dscto_tarjeta": dscto_tarjeta,
        "promo": promo or "",
        "disponible": 1 if disponible else 0,
        "url": url or "",
    }


def esta_en_oferta(fila):
    return float(fila["dscto_web"] or 0) >= DSCTO_MINIMO


def tiene_tarjeta(fila):
    return fila["precio_tarjeta"] not in ("", None) and \
        float(fila["dscto_tarjeta"] or 0) >= DSCTO_MINIMO


def tiene_algo(fila):
    """¿Tiene cualquier tipo de rebaja hoy? (web, tarjeta o 2x/3x)."""
    return esta_en_oferta(fila) or tiene_tarjeta(fila) or bool(fila["promo"])
