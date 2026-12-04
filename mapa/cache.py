import threading
import time

_guardado = {}              # clave -> (instante en que se guardó, valor)
_ultima_peticion = {}       # fuente -> instante de la última petición
_cerrojos = {}              # clave -> cerrojo de esa clave
_cerrojo_general = threading.Lock()     # protege el propio diccionario de cerrojos


def _cerrojo(clave):
    """Devuelve el cerrojo de una clave (lo crea la primera vez)."""
    with _cerrojo_general:
        if clave not in _cerrojos:
            _cerrojos[clave] = threading.Lock()
        return _cerrojos[clave]


def obtener(clave, segundos, funcion):
    """Devuelve el valor guardado de 'clave' si tiene menos de 'segundos'; si no, llama a funcion()."""
    with _cerrojo(clave):
        guardado = _guardado.get(clave)
        if guardado and time.time() - guardado[0] < segundos:
            return guardado[1]                  
        try:
            valor = funcion()
        except Exception:
            if guardado:                        
                print(f"Fuente caída para {clave}: uso el dato de hace "
                      f"{int(time.time() - guardado[0])} s")
                return guardado[1]
            raise                               
        _guardado[clave] = (time.time(), valor)
        return valor


def turno(fuente, intervalo=1.0):
    """Espera lo necesario para que entre dos peticiones a 'fuente' pase al menos 'intervalo' segundos."""
    with _cerrojo("turno:" + fuente):
        espera = intervalo - (time.time() - _ultima_peticion.get(fuente, 0))
        if espera > 0:
            time.sleep(espera)
        _ultima_peticion[fuente] = time.time()