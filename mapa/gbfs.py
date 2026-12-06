import requests

CABECERAS = {"User-Agent": "Mozilla/5.0"}


def posiciones(url_indice):
    """Devuelve un diccionario {id de estación: (latitud, longitud)}."""
    indice = requests.get(url_indice, headers=CABECERAS, timeout=20).json()
    # El índice trae la lista de ficheros por idioma; cogemos el primero que haya.
    feeds = next(iter(indice["data"].values()))["feeds"]
    url = next(f["url"] for f in feeds if f["name"] == "station_information")

    informacion = requests.get(url, headers=CABECERAS, timeout=20).json()
    resultado = {}
    for e in informacion["data"]["stations"]:
        resultado[str(e["station_id"])] = (e["lat"], e["lon"])
    return resultado
