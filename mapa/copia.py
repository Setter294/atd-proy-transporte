"""Copia en disco de las listas de paradas: si una fuente no contesta al arrancar, se usa la última buena.

Las listas de paradas casi no cambian, así que guardarlas en mapa/cache/ y reutilizarlas es seguro.
"""
import json
from pathlib import Path

CARPETA = Path(__file__).parent / "cache"


def con_copia(nombre, descargar):
    """Llama a descargar(); si va bien guarda el resultado en cache/<nombre>.json y lo devuelve.
    Si falla, devuelve la copia guardada (y si no hay copia, el error sigue hacia arriba)."""
    fichero = CARPETA / f"{nombre}.json"
    try:
        datos = descargar()
        CARPETA.mkdir(exist_ok=True)
        fichero.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        return datos
    except Exception as error:
        print(f"{nombre}: la fuente no ha contestado, uso la copia en disco:", error)
        return json.loads(fichero.read_text(encoding="utf-8"))
