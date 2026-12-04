"""Consulta el servidor TCP desde la terminal: python cliente.py Madrid bici."""

import sys
from socket import create_connection

HOST = "127.0.0.1"
PUERTO = 10000
TIEMPO_ESPERA = 60


def main():
    if len(sys.argv) != 3:
        print("Uso: python cliente.py <ciudad> <bici|bus|metro>", file=sys.stderr)
        return 2

    ciudad, medio = sys.argv[1:]
    peticion = f"{ciudad};{medio}\r\n"

    try:
        with create_connection((HOST, PUERTO), timeout=TIEMPO_ESPERA) as conexion:
            conexion.sendall(peticion.encode("utf-8"))
            with conexion.makefile("r", encoding="utf-8") as entrada:
                respuesta = entrada.read()
    except ConnectionRefusedError:
        print(
            f"Conexión rechazada en {HOST}:{PUERTO}. Ejecuta python servidor.py.",
            file=sys.stderr,
        )
        return 1
    except TimeoutError:
        print(
            "Tiempo de espera agotado al comunicarse con el servidor.", file=sys.stderr
        )
        return 1
    except (OSError, UnicodeDecodeError) as error:
        print(f"Error al comunicarse con el servidor: {error}", file=sys.stderr)
        return 1

    if not respuesta:
        print(
            "El servidor cerró la conexión sin enviar una respuesta.", file=sys.stderr
        )
        return 1

    print(respuesta, end="")
    return 1 if respuesta.startswith("ERROR:") else 0


if __name__ == "__main__":
    sys.exit(main())
