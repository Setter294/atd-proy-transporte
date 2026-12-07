
![Banner del proyecto](./assets/image_9e4333f8.jpg)

# Transporte público en tiempo real: Valencia, Madrid y Barcelona

Proyecto de **Adquisición y Transmisión de Datos** (Grado en Ciencia de Datos, UPV).

Obtiene datos de bicicletas compartidas, autobuses, metro y meteorología de las tres ciudades. Utiliza `requests` y `BeautifulSoup` para la adquisición, y cadenas, `re`, `datetime` y `pandas` para el filtrado.

Incorpora comunicación cliente-servidor mediante sockets TCP y una aplicación web con FastAPI, Leaflet y OpenStreetMap que muestra en un mapa el transporte de las tres ciudades en tiempo real.

**Mapa en línea: [mapa.paucs.org](https://mapa.paucs.org)**

## Flujo

```text
cliente.py -> servidor.py (TCP) -> main.py
                                     -> módulos de ciudad -> API de cada fuente
                                     -> filtrado.py -> datos homogéneos
                                     -> Tiempo/tiempo.py (consultas de bici)
cliente.py <- respuesta CSV o error <- servidor.py

Navegador (Leaflet) <-> mapa/api.py (HTTP/JSON, con caché)
                         -> módulos de ciudad + filtrado.py + Tiempo/tiempo.py (tiempo real)
                         -> listas de paradas con coordenadas:
                            Valencia: GTFS EMT + estaciones FGV
                            Madrid: GTFS EMT + GTFS Metro (CRTM)
                            Barcelona: API de TMB (transit)
                            Bicis de Madrid y Barcelona: GBFS (station_information)
```

También se conserva el menú original de `main.py`, que muestra una tabla y guarda las consultas no vacías en `datos/`.

## Fuentes de datos

| Ciudad | Bicicletas | Autobuses | Metro |
|---|---|---|---|
| Valencia | Valenbisi | EMT Valencia (XML) | Metrovalencia (FGV) |
| Madrid | BiciMAD (GBFS) | EMT Madrid (MobilityLabs) | Metro de Madrid (CRTM) |
| Barcelona | Bicing (GBFS) | Bus TMB | Metro TMB |

La información meteorológica se obtiene de Open-Meteo, sin clave. Las consultas de autobús y metro desde `main.py` y el servidor TCP utilizan las paradas o estaciones configuradas en los módulos de cada ciudad.

Los trenes salen de los datos abiertos de Renfe (horarios GTFS de AVE y Larga Distancia, y posiciones y retrasos en tiempo real), sin clave.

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
| `mapa/api.py` | API HTTP y servidor de la página web del mapa. Usa los módulos de ciudad, `filtrado.py` y `Tiempo/tiempo.py` sin modificarlos. |
| `mapa/cache.py` | Caché en memoria compartida por todos los usuarios y límite de 1 petición por segundo a cada fuente. |
| `mapa/copia.py` | Copia en disco de las listas de paradas, para usarla si una fuente no responde. |
| `mapa/gbfs.py` | Posiciones de las estaciones de BiciMAD y Bicing (GBFS `station_information`). |
| `mapa/paradas_valencia.py` | Lee las paradas de EMT Valencia del fichero GTFS. |
| `mapa/paradas_metro.py` | Descarga las estaciones de FGV y mantiene una copia local. |
| `mapa/paradas_madrid.py` | Descarga los GTFS de la EMT de Madrid y del Metro de Madrid (CRTM) y lee sus paradas. |
| `mapa/paradas_barcelona.py` | Paradas de bus y estaciones de metro de Barcelona desde la API de TMB. |
| `mapa/renfe.py` | Trenes de Renfe entre Valencia, Madrid y Barcelona: horarios, posición y retraso. |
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

### 3. Aplicación web: mapa interactivo

Disponible en **[mapa.paucs.org](https://mapa.paucs.org)** (servido desde una Raspberry Pi mediante Cloudflare Tunnel). Para ejecutarlo en local:

1. Descargar el [GTFS de EMT Valencia](https://opendata.vlci.valencia.es/en/dataset/google-transit-lines-stops-bus-schedules) y guardarlo, sin descomprimir, como `mapa/gtfs/emt_valencia.zip`. Es el único fichero que hay que descargar a mano; sin él no aparecen los autobuses de Valencia.
2. Desde la raíz, iniciar el servidor y abrir [http://127.0.0.1:8000](http://127.0.0.1:8000):

```bash
python -m uvicorn mapa.api:app --host 127.0.0.1 --port 8000
```

El resto de paradas se descargan al arrancar (FGV, GTFS de la EMT y del Metro de Madrid, API de TMB con las claves del `.env`) y se guardan en `mapa/gtfs/` y `mapa/cache/` para usarlas si una fuente no responde. El primer arranque tarda más. No hace falta `servidor.py`.

**Qué muestra:** selector de ciudad, tiempo actual y capas de bicis, autobús y metro que se pueden activar y desactivar. Cada estación de bici muestra sus bicis libres (verde: 5 o más, naranja: 1 a 4, rojo: ninguna) y, al tocarla, los anclajes y un aviso si llueve. Al tocar una parada de autobús o metro aparecen las próximas llegadas. El botón **Renfe** muestra los AVE y Larga Distancia que unen dos de las tres ciudades, con su posición en tiempo real; al tocar un tren aparecen su retraso y sus paradas.

**Cómo obtiene los datos:** usa los módulos de cada ciudad, `filtrado.py` y `Tiempo/tiempo.py` sin modificarlos. Para no saturar las fuentes, guarda las respuestas un tiempo y las comparte entre usuarios (bicis 60 s, llegadas 30 s, trenes 15 s, tiempo 10 min) y envía como mucho una petición por segundo a cada fuente.

| Ruta GET | Descripción |
|---|---|
| `/api/{ciudad}/paradas/{tipo}` | Paradas con coordenadas (`tipo`: `bici`, `bus` o `metro`). |
| `/api/{ciudad}/info/{tipo}/{id}` | Próximas llegadas de autobús o metro. |
| `/api/{ciudad}/tiempo` | Temperatura y si llueve. |
| `/api/renfe/trenes` | Trenes de Renfe del corredor, con posición, retraso y paradas. |
| `/docs` | Documentación automática de FastAPI. |

`{ciudad}` es `valencia`, `madrid` o `barcelona`. Ejemplos: `/api/valencia/info/bus/1750`, `/api/madrid/info/metro/4_12`.

### 4. Ejecución desde Jupyter Notebook

En un notebook en la raíz del proyecto:

```python
%pip install -r requirements.txt -r mapa/requirements.txt
%run main.py Barcelona bici
```

Para el mapa, ejecutar `!{sys.executable} -m uvicorn mapa.api:app --port 8000` (tras `import sys`) y abrir `http://127.0.0.1:8000`; se detiene interrumpiendo el kernel.

## Posibles problemas

| Problema | Qué comprobar |
|---|---|
| No se encuentra un módulo | Instalar los dos ficheros de dependencias y ejecutar desde la raíz. |
| El cliente TCP no conecta | Que `servidor.py` esté ejecutándose en el puerto 10000. |
| No aparecen los autobuses de Valencia | Que exista `mapa/gtfs/emt_valencia.zip`; reiniciar Uvicorn. |
| No aparecen paradas de Barcelona | `TMB_APP_ID` y `TMB_APP_KEY` en el `.env`. |
| Una capa indica "no responde" | La fuente no ha contestado; volver a seleccionar la ciudad pasado un momento. |
