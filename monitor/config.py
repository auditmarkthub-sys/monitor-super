"""Configuración del monitor de precios.

Aquí se decide QUÉ se revisa en cada supermercado. Si quieres quitar o
agregar una categoría, edita solo las listas de abajo.
"""

ZONA_HORARIA = "America/Lima"

# Pausa entre consultas (segundos) para no saturar las webs
PAUSA = 0.4

# Categorías comunes para poder comparar los tres supermercados
# (cada super llama distinto a sus secciones; aquí se unifican)
CAT_ABARROTES = "Abarrotes"
CAT_FRUTAS = "Frutas y Verduras"
CAT_CARNES = "Carnes, Aves y Pescados"
CAT_LACTEOS = "Lácteos y Huevos"
CAT_EMBUTIDOS = "Embutidos y Quesos"
CAT_DESAYUNO = "Desayunos"
CAT_PANADERIA = "Panadería"
CAT_CONGELADOS = "Congelados"
CAT_BEBIDAS = "Bebidas"
CAT_LICORES = "Licores"
CAT_LIMPIEZA = "Limpieza"
CAT_CUIDADO = "Cuidado Personal"
CAT_BEBES = "Bebés"
CAT_MASCOTAS = "Mascotas"
CAT_PREPARADOS = "Comidas Preparadas"
CAT_SNACKS = "Snacks y Dulces"

# ---------------------------------------------------------------------------
# Plaza Vea (plataforma VTEX). Precio web único a nivel nacional: la web no
# separa precios por ciudad (se verificó con el código postal de Cajamarca).
# ---------------------------------------------------------------------------
PLAZA_VEA = {
    "nombre": "Plaza Vea",
    "base": "https://www.plazavea.com.pe",
    "parametros": {},  # sc=1 por defecto
    "tarjeta": "Tarjeta oh!",
    # id de categoría raíz -> categoría común
    "categorias": {
        431: CAT_ABARROTES,
        77: CAT_FRUTAS,
        814: CAT_CARNES,
        845: CAT_LACTEOS,
        621: CAT_EMBUTIDOS,
        478: CAT_DESAYUNO,
        493: CAT_PANADERIA,
        210: CAT_CONGELADOS,
        2: CAT_BEBIDAS,
        4180: CAT_LICORES,
        399: CAT_LIMPIEZA,
        297: CAT_CUIDADO,
        1503: CAT_BEBES,
        620: CAT_MASCOTAS,
        1073: CAT_PREPARADOS,
    },
}

# ---------------------------------------------------------------------------
# Metro (plataforma VTEX, Cencosud). Se usa la región de Cajamarca
# (ubigeo 060101); hoy sus precios web son los mismos que en Lima.
# ---------------------------------------------------------------------------
METRO = {
    "nombre": "Metro",
    "base": "https://www.metro.pe",
    "parametros": {"sc": "1"},
    "codigo_postal": "060101",  # Cajamarca
    "tarjeta": "Tarjeta Cencosud",
    "categorias": {
        1700: CAT_ABARROTES,
        800: CAT_FRUTAS,
        1001327: CAT_CARNES,
        1001436: CAT_LACTEOS,
        1400: CAT_EMBUTIDOS,
        1001253: CAT_DESAYUNO,
        1001374: CAT_PANADERIA,
        1200: CAT_CONGELADOS,
        1800: CAT_BEBIDAS,
        2100: CAT_LICORES,
        1900: CAT_LIMPIEZA,
        2200: CAT_CUIDADO,
        1000143: CAT_BEBES,
        2000: CAT_MASCOTAS,
        1001402: CAT_PREPARADOS,
    },
}

# ---------------------------------------------------------------------------
# Tottus (plataforma Falabella). Aquí SÍ hay grupo de precios por ciudad:
# Cajamarca distrito usa el grupo de precios 24 (Lima usa el 2).
# ---------------------------------------------------------------------------
TOTTUS = {
    "nombre": "Tottus",
    "base": "https://www.tottus.com.pe",
    "tarjeta": "Tarjeta CMR",
    # Ubicación Cajamarca / Cajamarca / Cajamarca
    "departamento_id": "fbeea2fc-e10b-4860-a548-a6c8ad87b463",
    "provincia_id": "6d02c2f3-c551-4985-a4ed-1d676e06b465",
    "distrito_nombre": "CAJAMARCA",
    # Respaldo por si la consulta de ubicación falla
    "respaldo": {
        "politicalId": "d4261eb1-275f-4e15-93c0-ee63eb505be2",
        "priceGroupId": "24",
        "zones": [
            "PPE3630", "URBANO_28", "PPE1415", "IMP_1", "PPE3164", "DISTRICT",
            "PPE6727", "IBIS_110", "PPE3659", "OLVAA_28", "PPE1476",
            "912_CAJAMARCA_CAJAMARCA", "PPE2923", "IBIS_305", "PPE4847",
            "PPE3602", "COUNTY", "PPE4972", "INT_CXP", "PPE4684", "PPE4713",
            "PPE3629", "STATE", "PPE4921", "60000", "PPE8", "PPE2492",
            "PPE1091", "PPE4910", "60101", "PPE942",
        ],
    },
    # id de categoría -> (nombre en la web, categoría común)
    "categorias": {
        "CATG16066": ("Abarrotes", CAT_ABARROTES),
        "CATG16050": ("Frutas-y-Verduras", CAT_FRUTAS),
        "CATG16076": ("Carnes", CAT_CARNES),
        "CATG16074": ("Pescados-y-Mariscos", CAT_CARNES),
        "CATG16061": ("Lacteos", CAT_LACTEOS),
        "CATG16060": ("Huevos-y-Fiambres", CAT_EMBUTIDOS),
        "CATG16065": ("Desayunos", CAT_DESAYUNO),
        "CATG16071": ("Panaderia-y-Pasteleria", CAT_PANADERIA),
        "CATG16062": ("Productos-Congelados", CAT_CONGELADOS),
        "CATG16068": ("Bebidas", CAT_BEBIDAS),
        "CATG16069": ("Bebidas-Alcoholicas", CAT_LICORES),
        "CATG16051": ("Limpieza", CAT_LIMPIEZA),
        "CATG16072": ("Cuidado-Personal", CAT_CUIDADO),
        "CATG16073": ("Bebes-y-Ninos", CAT_BEBES),
        "CATG16055": ("Mundo-Mascotas", CAT_MASCOTAS),
        "CATG16064": ("Platos-Preparados", CAT_PREPARADOS),
        "CATG16059": ("Dulces-y-Galletas", CAT_SNACKS),
        "CATG16058": ("Snacks", CAT_SNACKS),
    },
}

CABECERAS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "es-PE,es;q=0.9",
}
