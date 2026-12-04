
![Banner del proyecto](./assets/image_9e4333f8.jpg)

# Transporte público en tiempo real: Valencia, Madrid y Barcelona

Proyecto de **Adquisición y Transmisión de Datos** (Grado en Ciencia de Datos, UPV).

Obtiene datos de bicicletas compartidas, autobuses, metro y meteorología de las tres ciudades. Utiliza `requests` y `BeautifulSoup` para la adquisición, y cadenas, `re`, `datetime` y `pandas` para el filtrado.

Incorpora comunicación cliente-servidor mediante sockets TCP y una aplicación web con FastAPI, Leaflet y OpenStreetMap para visualizar el transporte de Valencia.

## Flujo

```text
cliente.py -> servidor.py (TCP) -> main.py
                                     -> módulos de ciudad -> API de cada fuente
                                     -> filtrado.py -> datos homogéneos
                                     -> Tiempo/tiempo.py (consultas de bici)
cliente.py <- respuesta CSV o error <- servidor.py

Navegador (Leaflet) <-> mapa/api.py (HTTP/JSON)
                         -> Valencia/valencia.py + filtrado.py
                         -> GTFS EMT + estaciones FGV
```

También se conserva el menú original de `main.py`, que muestra una tabla y guarda las consultas no vacías en `datos/`.

## Fuentes de datos

| Ciudad | Bicicletas | Autobuses | Metro |
|---|---|---|---|
| Valencia | Valenbisi | EMT Valencia (XML) | Metrovalencia (FGV) |
| Madrid | BiciMAD (GBFS) | EMT Madrid (MobilityLabs) | Metro de Madrid (CRTM) |
| Barcelona | Bicing (GBFS) | Bus TMB | Metro TMB |

La información meteorológica se obtiene de Open-Meteo, sin clave. Las consultas de autobús y metro desde `main.py` y el servidor TCP utilizan las paradas o estaciones configuradas en los módulos de cada ciudad.

## Estructura del proyecto

| Archivo | Qué hace |
|---|---|
| `main.py` | Coordina adquisición, filtrado y meteorología; conserva el menú y exportación CSV originales. |
| `filtrado.py` | Homogeneiza nombres, líneas, minutos e identificadores; elimina duplicados y estaciones sin datos recientes. |
| `Valencia/valencia.py` | Adquisición de Valenbisi, EMT y Metrovalencia. |
| `Madrid/madrid.py` | Adquisición de BiciMAD, EMT y Metro de Madrid. |
| `Barcelona/barcelona.py` | Adquisición de Bicing y autobuses y metro de TMB. |
| `Tiempo/tiempo.py` | Temperatura y lluvia mediante Open-Meteo. |
| `servidor.py` | Recibe peticiones TCP y devuelve los datos filtrados en CSV. |
| `cliente.py` | Envía peticiones al servidor TCP y muestra la respuesta. |
| `mapa/api.py` | API HTTP y servidor de la página web del mapa. |
| `mapa/paradas_gtfs.py` | Lee las paradas de EMT Valencia del fichero GTFS. |
| `mapa/paradas_metro.py` | Descarga las estaciones de FGV y mantiene una copia local. |
| `mapa/static/index.html` | Interfaz del mapa con Leaflet y OpenStreetMap. |
| `requirements.txt` | Dependencias generales. |
| `mapa/requirements.txt` | Dependencias de la aplicación web. |
| `.env.ejemplo` | Plantilla de credenciales de las API. |

## Instalación y configuración

Se necesita Python 3, pip y conexión a Internet. Ejecutar los comandos desde la carpeta raíz del proyecto (donde está `main.py`).

```bash
python -m pip install -r requirements.txt
python -m pip install -r mapa/requirements.txt
```

Los autobuses de Madrid y los autobuses y metro de Barcelona necesitan claves. Copiar `.env.ejemplo` como `.env` en la raíz y rellenar los valores correspondientes:

```dotenv
EMT_MADRID_CLIENT_ID=
EMT_MADRID_PASSKEY=
TMB_APP_ID=
TMB_APP_KEY=
```

No subir el fichero `.env` a Git. Las consultas que no requieren estas claves pueden realizarse sin configurarlas.

## Cómo se ejecuta

### 1. Programa original (menú o consulta directa)

```bash
python main.py
python main.py Valencia bici
python main.py Barcelona bici
python Valencia/valencia.py
```

Ciudades admitidas: `Valencia`, `Madrid`, `Barcelona`.

Medios: `bici`, `bus`, `metro`.

### 2. Comunicación cliente-servidor TCP

Abrir una terminal e iniciar el servidor:

```bash
python servidor.py
```

En otra terminal, desde la raíz del proyecto, ejecutar el cliente:

```bash
python cliente.py Valencia bici
python cliente.py Madrid bus
python cliente.py Barcelona metro
```

El servidor escucha en `127.0.0.1:10000`.

El protocolo utiliza una petición por conexión, codificada en UTF-8 y terminada en CRLF, con formato `ciudad;medio\r\n` (por ejemplo, `Valencia;bici\r\n`). El límite de petición es de 128 bytes.

La respuesta contiene una cabecera `OK: N filas`, información meteorológica si se consulta bici, y los datos en CSV; si ocurre un error devuelve un mensaje `ERROR:`.

El cliente muestra la respuesta en la terminal, no guarda automáticamente un fichero CSV.

### 3. Aplicación web: mapa interactivo de Valencia

Actualmente el mapa está implementado para Valencia; Madrid y Barcelona están disponibles mediante las consultas de consola y TCP.

#### Preparación de las paradas de autobús

Descargar el GTFS de EMT Valencia y colocar el ZIP, sin descomprimir, en:

`mapa/gtfs/emt_valencia.zip`

Debe contener `stops.txt` en su raíz. Crear la carpeta `gtfs` si no existe.

Este fichero no está incluido en el repositorio. Sin él, la capa de autobuses estará vacía.

#### Preparación de las estaciones de metro

Las estaciones de metro se descargan de FGV al arrancar. Se guarda una copia en `mapa/cache/metro_estaciones.json` para utilizarla si la descarga falla posteriormente.

Si no hay conexión ni copia previa, la capa de metro estará vacía.

#### Ejecución del mapa

Iniciar el servidor web desde la raíz:

```bash
python -m uvicorn mapa.api:app --host 127.0.0.1 --port 8000
```

Abrir en el navegador:

[http://127.0.0.1:8000](http://127.0.0.1:8000)

No es necesario iniciar `servidor.py` para utilizar el mapa: la API HTTP consulta directamente los módulos de Valencia.

#### Funcionalidades del mapa

El mapa permite activar y desactivar tres capas:

- **Valenbisi:** bicicletas y anclajes libres.
  - Verde: 5 o más bicicletas.
  - Naranja: de 1 a 4 bicicletas.
  - Rojo: ninguna bicicleta.
  - Los datos se consultan al cargar la página; para actualizarlos, recargarla.

- **EMT:** paradas de autobús, líneas, destinos y minutos de espera al abrir un marcador.

- **Metrovalencia:** estaciones, próximas llegadas e incidencias al abrir un marcador.

La página requiere conexión a Internet para las fuentes de datos, Leaflet y el fondo de OpenStreetMap.

#### Rutas de la API HTTP

| Ruta GET | Descripción |
|---|---|
| `/` | Página web del mapa. |
| `/api/paradas/bici` | Estaciones de Valenbisi con disponibilidad. |
| `/api/paradas/bus` | Paradas de EMT cargadas desde GTFS. |
| `/api/paradas/metro` | Estaciones de Metrovalencia. |
| `/api/info/bus/{id_parada}` | Próximas llegadas de autobús. |
| `/api/info/metro/{id_parada}` | Próximas llegadas e incidencias de metro. |
| `/docs` | Documentación interactiva automática de FastAPI. |

### 4. Ejecución desde Jupyter Notebook

Crear un notebook en la raíz del proyecto e instalar las dependencias en celdas:

```python
%pip install -r requirements.txt
%pip install -r mapa/requirements.txt
```

Para realizar una consulta directa:

```python
%run main.py Barcelona bici
```

Para abrir el mapa:

```python
import sys
!{sys.executable} -m uvicorn mapa.api:app --host 127.0.0.1 --port 8000
```

Mientras la celda permanece en ejecución, abrir `http://127.0.0.1:8000` en el navegador.

Para detener el servidor, interrumpir el kernel. En una terminal se puede detener con `Ctrl+C`.

## Posibles problemas

| Problema | Qué comprobar |
|---|---|
| No se encuentra un módulo | Instalar los dos ficheros de dependencias y ejecutar desde la raíz. |
| El cliente TCP no conecta | Comprobar que `servidor.py` está ejecutándose en el puerto 10000. |
| El navegador no abre el mapa | Comprobar que Uvicorn está ejecutándose en el puerto 8000. |
| No aparecen paradas de autobús | Comprobar `mapa/gtfs/emt_valencia.zip` y reiniciar Uvicorn. |
| No aparecen estaciones de metro | Revisar la conexión a FGV y la existencia de la copia local. |
| No hay datos en tiempo real | Revisar la conexión, la disponibilidad de la API externa y las credenciales cuando sean necesarias. |
