# Subsonic Festival · Microservicios (Práctica 2, ASEE 2026/27)

Los 8 componentes de la arquitectura de la Práctica 1, cada uno como un microservicio
**Python + FastAPI** generado desde su especificación OpenAPI (`subsonic/openapi/*.yaml`).
La aplicación monolítica `subsonic/` no se toca y sigue funcionando como antes.

| Microservicio | Carpeta | Puerto | Responsable | Estado |
|---|---|---|---|---|
| C1 Usuarios | `c1_usuarios/` | 8001 | Gledson | **Completo** (14 operaciones), en memoria y en Firebase (Firestore, Authentication y Storage) |
| C2 Escaleta | `c2_escaleta/` | 8002 | Francisco Javier Borox | **Completo** (10 operaciones), en memoria y en Firebase; llama a C3 y C4 por HTTP |
| C3 Catálogo | `c3_catalogo/` | 8003 | Gledson | **Completo** (14 operaciones), en memoria y en Firebase |
| C4 Espacios | `c4_espacios/` | 8004 | Hugo | **Completo** (11 operaciones), en memoria y en Firebase |
| C5 Entradas | `c5_entradas/` | 8005 | Hugo | **Completo** (12 operaciones), en memoria y en Firebase |
| C6 Merchandising | `c6_merchandising/` | 8006 | Hugo | **Completo** (10 operaciones), en memoria y en Firebase |
| C7 Analítica | `c7_analitica/` | 8007 | Francisco Javier Borox | **Completo** (6 operaciones), en memoria y en Firebase; llama a C3 y C2 por HTTP |
| C8 Gateway | `c8_gateway/` | 8000 | Francisco Javier Borox | **Completo** (28 operaciones): sesión, permisos y reenvío a C1–C7; es la API que usa la web |

Las 105 operaciones de los YAML están generadas e implementadas. Los productores C1–C6 entregan
sus eventos de dominio a los consumidores y C2 y C7 llaman a los demás por HTTP: ver
[Comunicación entre microservicios](#comunicación-entre-microservicios-semana-3).

## Puesta en marcha

Un entorno virtual para todos los microservicios, **separado del de `subsonic/`**
(usan otra versión de FastAPI). Desde la raíz del repositorio:

```
python -m venv servicios/.venv
servicios\.venv\Scripts\activate          (Windows)
source servicios/.venv/bin/activate       (Linux/Mac)
pip install -r servicios/requirements.txt
```

## Uso

```
python servicios/arrancar.py todos     # los 8 a la vez, cada uno en su puerto (Ctrl+C los para)
python servicios/arrancar.py c3        # solo C3 -> http://localhost:8003/docs
python servicios/arrancar.py c2 --simuladas      # C2 solo, sin C3 ni C4 (respuestas simuladas)
python servicios/arrancar.py todos --firebase    # con la base de datos real de Firestore
python servicios/probar.py             # pruebas de cada microservicio
python servicios/probar.py e2e         # pruebas de extremo a extremo (arranca los 8)
python servicios/token_dev.py admin    # contexto de seguridad para probar en /docs
```

## Firebase

Todos los microservicios usan el proyecto de Firebase de PI, con la misma clave de servicio
(`subsonic/model/dao/firebase/credentials.json`, que no se sube a git). Cada microservicio solo
usa sus colecciones: la lista completa, y cómo escribir los DAO de Firebase, está en
[`MODELO_DATOS.md`](MODELO_DATOS.md).

```
python servicios/revisar_firebase.py               # qué colecciones y campos hay (no cambia nada)
python servicios/migrar_firebase.py                # simula la preparación de la base de datos
python servicios/migrar_firebase.py --aplicar      # la aplica (una vez, una sola persona)
python servicios/token_firebase.py correo clave    # ID token real para POST /auth/session de C1
python servicios/comprobar_firebase.py             # los DAO de Firebase leen bien los datos reales (no cambia nada)
```

### Secreto del contexto de seguridad

C8 firma con HMAC-SHA256 el contexto `{user_id, role}` que reenvía a C1–C7 (ADR-11), y cada
microservicio comprueba la firma con el secreto de la variable **`SUBSONIC_CONTEXT_SECRET`**, que tiene
que ser el mismo en los 8. Si no se da, se usa el de desarrollo (`subsonic-desarrollo`), que está en el
repositorio: vale para los datos de prueba, pero con él cualquiera podría firmar un contexto de admin.
Por eso `arrancar.py --firebase` no arranca sin un secreto propio:

```
python -c "import secrets; print(secrets.token_hex(32))"     # generar uno
set SUBSONIC_CONTEXT_SECRET=<el secreto>                     (Windows)
export SUBSONIC_CONTEXT_SECRET=<el secreto>                  (Linux/Mac)
python servicios/arrancar.py todos --firebase
```

Además, `arrancar.py` solo abre a la red C8 (en `0.0.0.0:8000`); C1–C7 escuchan en `127.0.0.1`, así que
desde otro ordenador solo se puede entrar por C8 (ADR-04).

Las operaciones con candado necesitan el **contexto de seguridad** `{user_id, role}` que
construye C8 (memoria 7.2, ADR-11). Para probarlas en `/docs`, genera uno con
`token_dev.py` y pégalo en el botón **Authorize**. Los usuarios demo son `demo_client`,
`demo_provider` y `demo_admin`. Para iniciar sesión en C1 (`POST /auth/session`) se usan
los ID token demo `demo-client`, `demo-provider` y `demo-admin` (en modo memoria; con
`--firebase` hace falta un ID token real, ver `token_firebase.py`).

## Arquitectura de cada microservicio

La misma que Subsonic: **controlador → lógica de negocio → DAO (Abstract Factory) → DTO**.

```
c3_catalogo/
  src/c3_catalogo/
    main.py      GENERADO   arranca la app (lo retoca generar.py)
    apis/        GENERADO   rutas del YAML = capa controlador. No se edita
    models/      GENERADO   modelos Pydantic del YAML = DTO. No se edita
    impl/        NUESTRO    lógica de negocio: una subclase por cada Base*Api de apis/
      comun.py              errores con el esquema Error, contexto de seguridad y eventos de dominio
    dao/         NUESTRO    interfaces DAO + memory/ + firebase/ + factory.py (Abstract Factory)
  tests/test_logica_c3.py   NUESTRO   pruebas de la lógica (con los datos en memoria)
  tests/test_firebase_c3.py NUESTRO   pruebas de los DAO de Firebase
  tests/firestore_falso.py  NUESTRO   Firestore de mentira para probar los DAO de Firebase
```

Para implementar un microservicio nuevo, mira `c3_catalogo/` como ejemplo:

1. En `dao/` crea las interfaces, su versión en memoria y la factoría.
2. En `impl/` crea una clase que herede de cada `Base*Api` de `apis/*_api_base.py` y
   escribe sus métodos. Usa `requerir_rol(...)` para los roles (`x-roles` del YAML),
   `contexto_opcional()` en las rutas con autenticación opcional y
   `ErrorApi.no_encontrado(...)`, `ErrorApi.conflicto(...)`, etc. para los errores.
3. Añade las pruebas en `tests/test_logica_cN.py` y pásalas con `probar.py`.
4. Haz los DAO de Firebase en `dao/firebase/` (ver `MODELO_DATOS.md`) y pruébalos con el
   Firestore falso en `tests/test_firebase_cN.py` y contra la base de datos real con
   `comprobar_firebase.py`.

## Regenerar desde los YAML

Si cambia un YAML, se regenera solo ese microservicio. `impl/`, `dao/`, `requirements.txt`,
`README.md` y nuestras pruebas no se tocan.

```
python servicios/generar.py c3
```

Hace falta **Node.js** y **Java**. La versión del generador está fijada en
`openapitools.json` (openapi-generator 7.10.0). Si `npx` no puede descargarlo, se puede
bajar el `.jar` de Maven Central y usar la variable `OPENAPI_GENERATOR_JAR`.

`generar.py` corrige lo que el generador `python-fastapi` hace mal con nuestros YAML:

| Problema del código generado | Corrección |
|---|---|
| Se salta las operaciones `x-internal` (p. ej. `POST /domain-events`) | Se genera desde una copia con la marca renombrada |
| Ignora la ruta base `/api/v1` de `servers` | Se añade el prefijo en `main.py` |
| `GET /users/me` entraba por `GET /users/{user_id}` | Rutas fijas antes que las que tienen parámetros |
| Todas las respuestas con 200 | Código de éxito del YAML (201, 204...) |
| Valores por defecto de enums sin comillas (C3 `sort`, C7 `granularity`) | Se ponen comillas |
| Respuesta PNG del QR de C5 tipada como `file` | Se usa `Response` |
| `?limit=2` rechazado por `strict=True` y listas en la URL no reconocidas | Se quitan en los parámetros de la URL |
| Exige el token también en operaciones de autenticación opcional | Decide la lógica con `requerir_rol()` |
| Los `DomainEvent` (oneOf) pierden los datos del cuerpo | Se validan con `from_dict` |
| Errores `{"detail": ...}` y 422 | Esquema `Error` del YAML y 400 (`impl/comun.py`) |
| Tests generados que no compilan | Se borran; las pruebas van en `test_logica_*.py` |

## Comunicación entre microservicios (semana 3)

Dos piezas comunes, iguales en los 8 microservicios (como `comun.py`):

- **`impl/llamadas.py`**: llamadas síncronas de consulta. `llamadas.get("c3", "/artists/x/validation")`
  va a `http://127.0.0.1:8003/api/v1/...` (127.0.0.1 y no localhost: en Windows localhost prueba antes IPv6 y cada conexión nueva tarda ~2 s) (se cambia con `SUBSONIC_URL_C3`, etc.), propaga el
  contexto de seguridad de la petición (ADR-11) y, si el otro no responde, lanza **503** para que
  la operación no guarde nada a medias. La usan los `ClientesHttp` de C2 (I-05 a C4, I-06 a C3) y
  de C7 (I-12 a C3 y C2). Las pruebas siguen usando los `ClientesSimulados`.
- **`impl/publicador.py`**: el publicador del outbox (ADR-13). Corre en un hilo dentro de cada
  productor (C1–C6). Cada segundo lee los eventos de `outbox_cN` sin `published_at`, los manda con
  `POST /api/v1/domain-events` a sus consumidores (tabla `CONSUMIDORES`, sacada de los YAML) y,
  cuando todos los han aceptado, les pone `published_at`. Si un consumidor está parado lo
  reintenta en la siguiente vuelta (al menos una vez); los consumidores descartan duplicados por
  `event_uuid` o `aggregate_version` (ADR-17). Llama con el pase de rol `publicador`.

| Evento | Lo publica | Lo reciben |
|---|---|---|
| EV-01 UsuarioRegistrado, EV-16 PreferenciasPrivacidadCambiadas | C1 | C7 |
| EV-02 RolCambiado | C1 | C8, C7 |
| EV-17 EventoCreado | C2 | C4, C5 |
| EV-03 EventoPublicado, EV-15 EventoModificado | C2 | C4, C5, C7 |
| EV-04 SlotProgramado, EV-05 SlotModificado | C2 | C3, C7 |
| EV-06 ArtistaActualizado | C3 | C7 |
| EV-07, EV-08, EV-09, EV-18 (alquileres y espacios) | C4 | C7 |
| EV-10, EV-11, EV-12, EV-19 (entradas y abonos) | C5 | C7 |
| EV-13 PedidoRealizado, EV-14 StockAgotado | C6 | C7 |

`arrancar.py` activa las dos cosas (`SUBSONIC_LLAMADAS=http`, `SUBSONIC_PUBLICADOR=1`); con
`--simuladas` y `--sin-publicador` se apagan. Las pruebas de extremo a extremo
(`e2e/test_sistema.py`, 12 pruebas) arrancan los 8 en los puertos 18000–18007 y comprueban:

- llamadas síncronas: C2 valida escenario y artista contra C4 y C3 de verdad, C7 recomienda con
  los datos de C3, y sin C3 C2 responde 503 y no guarda nada;
- que cada evento llega a quien lo consume: el borrador de C2 a C4 y C5 (EV-17), el cambio de rol
  a C7 (EV-02), la compra y la cancelación de una entrada a C7 (EV-10, 11 y 12), la solicitud y la
  aceptación de un alquiler a C7 (EV-07, 08 y 18), el cambio de artista de una actuación a C3, que
  libera al anterior (EV-04 y 05), el cambio de nombre de un evento a sus espacios de C4 (EV-15) y
  el consentimiento de recomendaciones a C7 (EV-16);
- la entrega al menos una vez: un pedido hecho con C7 parado le llega al volver, y el mismo evento
  entregado dos veces solo cuenta una vez.

Con el publicador apagado fallan 10 de las 12: solo pasan la de las recomendaciones, que es una
llamada síncrona, y la del evento repetido, que lo manda la propia prueba.

`e2e/test_gateway.py` (5 pruebas) repite los flujos entrando por C8 en el puerto 18000, como la web: sesión
con cookie y permisos (401, 403 y 404 para las operaciones internas), `GET /status`, compra y cancelación de
una entrada, alquiler de un espacio con su aprobación, el encaminamiento `/api/v1/cN/...` que usa el
administrador para montar el evento, y que tras un cambio de rol la sesión antigua da 401 (EV-02 a C8).

## Web sobre los microservicios

La aplicación web de `subsonic/` funciona sobre C8 con `python subsonic/main.py --microservicios`
(en http://127.0.0.1:8080, con su propio entorno virtual): lee y escribe todos sus datos a través
de la API de C8. Los pasos completos están en el [README de la raíz](../README.md#cómo-arrancarlo).

## Emulador de Firebase y datos de prueba (Práctica 3)

Con Docker, la base de datos es el **emulador oficial de Firebase** (contenedor `firebase`,
[`docker/firebase/`](../docker/firebase)): Firestore, Authentication y Storage en local, con los
datos guardados en un volumen. Los microservicios no cambian: si existe la variable
`FIRESTORE_EMULATOR_HOST`, `firebaseConnector.py` se conecta al emulador sin clave de servicio, y
las bibliotecas de Google mandan Authentication y Storage a `FIREBASE_AUTH_EMULATOR_HOST` y
`STORAGE_EMULATOR_HOST`.

| Variable | Valor en Docker |
|---|---|
| `SUBSONIC_MODE` | `firebase` |
| `FIRESTORE_EMULATOR_HOST` | `firebase:8080` |
| `FIREBASE_AUTH_EMULATOR_HOST` | `firebase:9099` |
| `STORAGE_EMULATOR_HOST` | `http://firebase:9199` |
| `GOOGLE_CLOUD_PROJECT` | `subsonic-local` |
| `SUBSONIC_FIRESTORE_BD` | `por-servicio` (cada microservicio en su propia base de datos, ver abajo) |

El emulador arranca vacío. El contenedor `semilla` ([`docker/semilla/`](../docker/semilla)) ejecuta
`sembrar_emulador.py` una vez, antes de C1–C7: llama a `dao/firebase/semilla.py` de cada
microservicio, que escribe en Firestore sus datos de prueba del modo memoria, y crea en
Authentication las cuentas de los usuarios de prueba (contraseña `subsonic-demo`). Cada
microservicio sembrado deja una marca en `_semilla/cN`, así que al volver a levantar el compose no
se pisan los datos que haya en el volumen. Con el emulador, C8 deja también el acceso demo
(`POST /auth/demo-session`).

Para hacer la semilla de un microservicio (`dao/firebase/semilla.py`), copia la de C3 (formato de PI)
o la de C2 (los datos de memoria ya tienen el formato de Firestore):

1. Una función `sembrar(conector)` que escribe con `conector.lote()` los datos de
   `dao/memory/memory_store.py` en sus colecciones, con el formato de `MODELO_DATOS.md`, y devuelve
   cuántos documentos ha escrito.
2. Una prueba `tests/test_semilla_cN.py` que siembra el Firestore falso y comprueba que los DAO de
   Firebase devuelven lo mismo que los de memoria (copia la de C3).

## Una base de datos de Firestore por microservicio

Por defecto los 8 microservicios guardan sus colecciones en la base de datos `(default)` del mismo
proyecto de Firebase: los datos están separados de forma lógica (cada uno solo usa sus colecciones),
pero comparten la misma instancia. Con `SUBSONIC_FIRESTORE_BD=por-servicio`, cada microservicio usa
**su propia base de datos de Firestore**, con el nombre de su código (`c1` … `c8`). Cada una es una
instancia aparte, con sus propios datos, reglas, índices y copias de seguridad, así que un
microservicio no puede leer ni escribir los datos de otro aunque quisiera. No cambia ningún DAO:
lo resuelve `firebaseConnector.py`, y `sembrar_emulador.py` siembra cada microservicio en la suya.

- **Emulador (Docker):** las bases de datos se crean solas al escribir en ellas.
- **Firebase real:** hay que crearlas una vez, por ejemplo
  `gcloud firestore databases create --database=c1 --location=eur3` (una por microservicio).
- Para un aislamiento todavía mayor se puede dar a cada microservicio su propio proyecto de Firebase,
  con su clave en `SUBSONIC_FIREBASE_CREDENTIALS`.

## Pruebas de concurrencia

[`e2e/test_concurrencia.py`](e2e/test_concurrencia.py) arranca los 8 microservicios contra el
**emulador de Firestore** (nunca contra la base de datos real), cada uno en su base de datos, con
C4, C5 y C6 en 3 procesos cada uno, como si fueran réplicas. Después lanza muchas peticiones a la vez
y comprueba que:

| Prueba | Qué se lanza a la vez | Qué tiene que cumplirse |
|---|---|---|
| `test_nunca_se_venden_mas_entradas_que_el_cupo` | 40 compras de un abono con cupo 15 | se venden exactamente 15 y C7 cuenta 15 |
| `test_el_stock_nunca_queda_negativo` | 30 pedidos de un producto con stock 10 | se venden 10, el stock queda en 0 y C7 cuenta 10 |
| `test_un_espacio_solo_lo_solicita_un_proveedor` | 12 proveedores piden el mismo espacio | solo se acepta una solicitud |
| `test_los_tres_servicios_cargados_a_la_vez` | las tres cosas anteriores juntas (60 peticiones) | cada servicio cumple lo suyo y los ingresos de C7 cuadran |
| `test_cada_microservicio_solo_escribe_en_su_base_de_datos` | (después de toda la carga) | cada base de datos solo tiene las colecciones de su dueño y la `(default)` está vacía |

Las peticiones que no salen bien tienen que acabar en 409 (agotado, sin stock, ya solicitado) o en
503 con `Retry-After`, nunca en un 500. Estas pruebas encontraron justo eso: con muchos pedidos a la
vez del mismo producto, Firestore no llegaba a confirmar alguna transacción y C6 respondía 500. Ahora
`FirebaseConnector.transaccion()` reintenta en varias tandas con una pausa aleatoria y, si aun así no
puede, `impl/comun.py` responde 503 sin haber guardado nada.

Hace falta Java 21 y el emulador de Firestore, que se descarga una vez con firebase-tools:

```
npm install -g firebase-tools
firebase setup:emulators:firestore
python servicios/probar.py e2e
```

Si no está instalado, estas cinco pruebas se saltan y las demás se pasan igual.
