"Conexion principal que se comunicara con main.py y con el resto de los modulos."

"Dejando un flujo similar a servidor --> main.py --> filtrado.py --> apis y herramientas --> vuelta al servidor."
"""Una peticion por conexion, del tipo: ciudad;medio\r\n Ejemplo: Valencia;bici\r\n
El servidor devuelve un CSV con los datos filtrados, o un mensaje de error."""

from socket import *
import json
from main import obtener, consultar_datos, CIUDADES, MEDIOS, mensaje_tiempo

# variables

HOST = "127.0.0.1"
PORT = 10000
MAX_PETICION = 128
TIEMPO_ESPERA = 15


def preparar_respuesta(linea):
    if len(linea) > MAX_PETICION:
        return "ERROR: petición demasiado larga\r\n"
    if not linea.endswith(b"\r\n"):
        return "ERROR: petición sin CRLF final\r\n"

    try:
        texto = linea.decode("utf-8").strip()
    except UnicodeDecodeError:
        return "ERROR: petición no UTF-8\r\n"

    ciudad, _, medio = texto.partition(";")

    ciudad = ciudad.strip().title()
    medio = medio.strip().lower()

    if ciudad not in CIUDADES or medio not in MEDIOS:
        return "ERROR: ciudad o medio no válidos\r\n"

    # Llamar a la función consultar_datos para obtener los datos filtrados

    try:
        tabla = consultar_datos(ciudad, medio)
        cabecera = f"OK: {len(tabla)} filas\r\n"

        if medio == "bici":
            aviso = mensaje_tiempo(ciudad)
            cabecera += aviso

        return (
            cabecera
            + "\r\n"
            + tabla.to_csv(index=False, encoding="utf-8", lineterminator="\r\n")
        )

    except Exception as e:
        print(
            f"Error al consultar la ciudad {ciudad} y medio {medio}: {type(e).__name__}"
        )
        return f"ERROR: {str(e)} error al consultar los datos\r\n"


def atender(cliente):
    cliente.settimeout(
        TIEMPO_ESPERA + 5
    )  # para que no se queda bloqueado indefinidamente esperando datos del cliente

    try:
        with cliente.makefile("rb") as entrada:
            linea = entrada.readline(MAX_PETICION + 1)

        if not linea:
            return
        respuesta = preparar_respuesta(linea)
    except TimeoutError:
        respuesta = "ERROR: Tiempo de espera agotado al leer la petición.\r\n"
    except OSError as error:
        print(f"Error al leer la conexión: {error}")
        return

    try:
        cliente.sendall(respuesta.encode("utf-8"))
    except OSError as error:
        print(f"Error al enviar la respuesta: {error}")


def servir():
    with socket(AF_INET, SOCK_STREAM) as servidor:  # servidor TCP
        servidor.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)

        servidor.bind((HOST, PORT))
        servidor.listen()
        print(f"Servidor escuchando en {HOST}:{PORT}")

        while True:
            cliente, direccion = servidor.accept()
            print("Conexión establecida con:", direccion)
            with cliente:
                atender(cliente)


if __name__ == "__main__":
    try:
        servir()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
