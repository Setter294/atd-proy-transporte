from Barcelona import barcelona
from Madrid import madrid

# (latitud, longitud) de cada parada, por su id. 2 para probar 
POSICIONES = {
    ("madrid", "bus"): {
        72: (40.4199, -3.6925),           # Cibeles - Casa de América
        3036: (40.3837, -3.7290),         # Camino Viejo de Leganés
    },
    ("madrid", "metro"): {
        "4_12": (40.4169, -3.7035),       # Sol
        "4_120": (40.4464, -3.6924),      # Nuevos Ministerios
    },
    ("barcelona", "bus"): {
        2559: (41.3706, 2.1876),          # Pg Joan de Borbó - Moll de Catalunya
        256: (41.3788, 2.1802),           # Moll de la Fusta
    },
    ("barcelona", "metro"): {
        "126,326": (41.3870, 2.1699),     # Catalunya
        "216,523": (41.4039, 2.1746),     # Sagrada Família
    },
}

NOMBRES_BUS = {
    72: "Cibeles - Casa de América",
    3036: "Camino Viejo de Leganés",
    2559: "Pg Joan de Borbó - Moll de Catalunya",
    256: "Moll de la Fusta",
}


def leer_paradas(ciudad, tipo):
    """Devuelve una lista de diccionarios {id, codigo, nombre, latitud, longitud, tipo}."""
    if ciudad == "madrid":
        modulo = madrid
        ids = madrid.PARADAS_EMT if tipo == "bus" else madrid.ESTACIONES_METRO
    else:
        modulo = barcelona
        ids = barcelona.PARADAS_BUS if tipo == "bus" else barcelona.ESTACIONES_METRO

    paradas = []
    for id_parada in ids:
        posicion = POSICIONES[(ciudad, tipo)].get(id_parada)
        if posicion is None:
            print(f"{ciudad} {tipo} {id_parada}: no tiene posición en paradas_repo.py, no se pinta")
            continue
        if tipo == "bus":
            nombre = NOMBRES_BUS.get(id_parada, f"Parada {id_parada}")
        else:
            nombre = modulo.ESTACIONES_METRO[id_parada]
        paradas.append({
            "id": id_parada, "codigo": id_parada, "nombre": nombre,
            "latitud": posicion[0], "longitud": posicion[1], "tipo": tipo,
        })
    return paradas
