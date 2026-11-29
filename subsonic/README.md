# Subsonic Festival — ASEE 2026/27

Aplicación web para la gestión del festival de música electrónica **Subsonic**.
Nació como proyecto de **Programación en Internet (PI)** y ahora es la base de las
prácticas de **Arquitecturas Software para Entornos Empresariales (ASEE)**.

> **Si acabas de llegar al grupo:** lee primero la sección [1. Arranque rápido](#1-arranque-rápido-5-minutos-sin-firebase).
> En 5 minutos tendrás la web funcionando en tu ordenador **sin necesitar ninguna credencial ni Internet**.
> Después lee [4. Arquitectura](#4-arquitectura-cómo-está-hecho) para entender cómo está construido.

---

## Índice

0. [Qué hace la aplicación](#0-qué-hace-la-aplicación)
1. [Arranque rápido (5 minutos, sin Firebase)](#1-arranque-rápido-5-minutos-sin-firebase)
2. [Modos de funcionamiento: Firebase o sin conexión](#2-modos-de-funcionamiento-firebase-o-sin-conexión)
3. [Cómo conseguir las credenciales de Firebase](#3-cómo-conseguir-las-credenciales-de-firebase)
4. [Arquitectura: cómo está hecho](#4-arquitectura-cómo-está-hecho)
5. [Estructura de carpetas](#5-estructura-de-carpetas)
6. [Back-end en detalle](#6-back-end-en-detalle)
7. [Front-end en detalle](#7-front-end-en-detalle)
8. [Base de datos](#8-base-de-datos)
9. [Usuarios, roles y sesiones](#9-usuarios-roles-y-sesiones)
10. [Rutas de la aplicación y API JSON](#10-rutas-de-la-aplicación-y-api-json)
11. [Relación con la Práctica 1 de ASEE](#11-relación-con-la-práctica-1-de-asee)
12. [Cómo añadir una funcionalidad nueva (receta)](#12-cómo-añadir-una-funcionalidad-nueva-receta)
13. [Problemas frecuentes](#13-problemas-frecuentes)
14. [Normas del equipo (git y seguridad)](#14-normas-del-equipo-git-y-seguridad)
15. [Qué cambió respecto a la versión de PI](#15-qué-cambió-respecto-a-la-versión-de-pi)
16. [Práctica 1.2: especificaciones OpenAPI](#16-práctica-12-especificaciones-openapi)

---

## 0. Qué hace la aplicación

Hay cuatro tipos de usuario y cada uno ve un menú distinto:

| Rol | Qué puede hacer |
|---|---|
| **Visitante** (sin login) | Ver eventos, buscarlos por nombre/fecha, ver el cartel de artistas y sus canciones, ver pases, merch, espacios y proveedores. |
| **Cliente** (`client`) | Todo lo anterior + comprar pases (entradas), comprar merch, ver "Mis compras", solicitar la cancelación de una entrada, editar su perfil. |
| **Proveedor** (`provider`) | Ver y filtrar espacios libres (food trucks, barras, merchandising…), solicitar su alquiler, ver "Mis espacios" y editar su servicio (aparece en la página pública de proveedores). |
| **Administrador** (`admin`) | Aprobar/rechazar cancelaciones de entradas y alquileres de espacios, ver la lista de usuarios y el **panel de estadísticas**. |

Tecnologías:

- **Back-end:** Python 3 + [FastAPI](https://fastapi.tiangolo.com/) (servidor: uvicorn).
- **Front-end:** plantillas HTML con **Jinja2** renderizadas en el servidor + **Bootstrap 5** + un poco de JavaScript (`fetch`).
- **Base de datos:** **Firebase Firestore** (NoSQL, en la nube). Alternativa sin conexión: datos **en memoria**.
- **Autenticación:** **Firebase Authentication** (Google y email/contraseña) + un acceso de prueba sin Firebase.
- **Patrones:** MVC + DAO + Abstract Factory + DTO.

---

## 1. Arranque rápido (5 minutos, sin Firebase)

### 1.1 Requisitos

- **Python 3.10, 3.11 o 3.12** (comprueba con `python --version` o, en Windows, `py --version`).
- Git (opcional, para clonar el repositorio).
- Un navegador.

### 1.2 Pasos

```bash
# 1) Entra en la carpeta del proyecto (la que contiene main.py)
cd subsonic

# 2) Crea un entorno virtual (solo la primera vez)
python -m venv venv            # Windows: py -m venv venv

# 3) Actívalo (cada vez que abras una terminal nueva)
source venv/bin/activate       # Linux / macOS
venv\Scripts\activate          # Windows (CMD o PowerShell)

# 4) Instala las dependencias (solo la primera vez)
pip install -r requirements.txt

# 5) Arranca en modo demo (sin Firebase, sin Internet)
python main.py --demo          # Windows: py main.py --demo
```

Abre **http://localhost:8000** en el navegador. Verás abajo a la derecha la etiqueta
**"Modo demo (datos en memoria)"**.

Para entrar, pulsa **Entrar** y elige **Cliente**, **Proveedor** o **Administrador**
en "acceso de prueba". No hace falta contraseña.

> ⚠️ En PowerShell, si al activar el venv sale un error de "ejecución de scripts
> deshabilitada", ejecuta una vez: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 1.3 Opciones de `main.py`

```bash
python main.py                 # modo AUTO: usa Firebase si puede; si no, modo demo
python main.py --demo          # fuerza datos en memoria
python main.py --firebase      # fuerza Firebase (si falla, NO arranca y te dice por qué)
python main.py --port 8080     # otro puerto
python main.py --no-reload     # sin recarga automática al guardar ficheros
```

Por defecto el servidor se **recarga solo** cada vez que guardas un `.py` o una plantilla,
así que no hace falta pararlo y volverlo a lanzar mientras programas. Para pararlo: `Ctrl + C`.

### 1.4 Desde PyCharm o VS Code

- **PyCharm:** abre la carpeta `subsonic/`, configura el intérprete del `venv`, clic derecho en
  `main.py` → *Run*. Para pasar `--demo`: *Run → Edit Configurations → Script parameters*.
- **VS Code:** abre la carpeta `subsonic/`, selecciona el intérprete del `venv`
  (`Ctrl+Shift+P` → *Python: Select Interpreter*) y ejecuta `python main.py --demo` en la terminal integrada.

---

## 2. Modos de funcionamiento: Firebase o sin conexión

La aplicación puede sacar los datos de **dos sitios distintos** sin cambiar ni una línea
del resto del código (esto es justo lo que demuestra el patrón Factory, ver sección 4):

| Modo | De dónde salen los datos | Necesita | ¿Se guardan los cambios? |
|---|---|---|---|
| **Firebase** | Firestore (nube) | `credentials.json` + Internet | Sí, y los ve todo el grupo |
| **Memoria / demo** | `model/dao/memory/memory_store.py` | Nada | No: se pierden al reiniciar el servidor |

### ¿Cómo se elige el modo?

Al arrancar, `Model.__init__()` (en `model/model.py`) sigue esta lógica:

```
¿--demo o SUBSONIC_MODE=memory?  ──sí──►  MODO DEMO
        │ no
        ▼
¿Existe credentials.json y es una clave de servicio válida?  ──no──►  MODO DEMO (*)
        │ sí
        ▼
¿Hay conexión con firestore.googleapis.com?  ──no──►  MODO DEMO (*)
        │ sí
        ▼
    MODO FIREBASE (y rellena Firestore con datos de ejemplo si está vacío)

(*) Con --firebase, en vez de caer a demo, la aplicación se detiene y muestra el error.
```

### ¿Cómo sé en qué modo estoy?

- La **etiqueta del pie de página** dice "Firebase" o "Modo demo (datos en memoria)".
- La **consola** muestra `>>> MODO FIREBASE` o `>>> MODO DEMO` al arrancar.
- **http://localhost:8000/api/v1/status** devuelve `"mode": "firebase"` o `"mode": "memory"`.

### ¿Qué funciona sin conexión?

Toda la aplicación: navegación, compras, alquileres, panel de admin, estadísticas…
(Bootstrap está descargado en `view/static/vendor`, no depende de Internet).
Lo único que **no** funciona sin conexión:

- El login con **Google/email** (necesita los servidores de Firebase) → usa el acceso de prueba.
- Las **imágenes** de eventos/artistas/merch (vienen de `picsum.photos`) → se muestra
  automáticamente `view/static/placeholder.svg` en su lugar.
- Los **audios** de muestra de las canciones (vienen de `soundhelix.com`).
- La tipografía *Inter* de Google Fonts (se usa la del sistema; se ve casi igual).

Por eso el modo demo es ideal para **presentaciones y defensas** donde el WiFi falla.

---

## 3. Cómo conseguir las credenciales de Firebase

> Solo necesitas esto para trabajar con la base de datos **compartida** del grupo.
> Para programar vistas o lógica, el modo demo es suficiente.

El proyecto de Firebase es **`subsonic-festival-941f5`**. Hay **dos ficheros de
configuración distintos**, y **ninguno se sube a git** (están en `.gitignore`):

| Fichero | Lo usa | Para qué | ¿Es secreto? |
|---|---|---|---|
| `model/dao/firebase/credentials.json` | Back-end (Python, Admin SDK) | Leer/escribir en Firestore y verificar logins | **Sí, muy secreto.** Da control total sobre la base de datos. |
| `firebase_web_config.json` (junto a `main.py`) | Front-end (navegador) | Mostrar el login con Google/email | No mucho (acaba visible en el navegador), pero lo tratamos igual. |

### 3.1 Paso previo: que te den acceso al proyecto

Pide a quien administra el proyecto (Hugo) que te añada en
**Firebase Console → ⚙️ Configuración del proyecto → Usuarios y permisos → Agregar miembro**
con tu cuenta de Google (rol *Editor*). Te llegará un correo; acéptalo.

### 3.2 `credentials.json` (clave de servicio del back-end)

1. Entra en https://console.firebase.google.com y abre el proyecto **subsonic-festival**.
2. ⚙️ (arriba a la izquierda) → **Configuración del proyecto** → pestaña **Cuentas de servicio**.
3. Con **Python** seleccionado, pulsa **Generar nueva clave privada** → **Generar clave**.
4. Se descarga un fichero tipo `subsonic-festival-941f5-firebase-adminsdk-xxxx.json`.
5. **Renómbralo a `credentials.json`** y colócalo en:
   ```
   subsonic/model/dao/firebase/credentials.json
   ```
6. Arranca con `python main.py` (o `python main.py --firebase` para asegurarte). En la consola
   debe salir `>>> MODO FIREBASE: usando Firestore.`

Lo recomendable es que **cada miembro genere su propia clave**: si alguien la pierde, se revoca
solo esa (*Google Cloud Console → IAM y administración → Cuentas de servicio → Claves*). Si aun
así os pasáis una clave, hacedlo por un canal privado: nunca en el repositorio, ni en un grupo
público, ni en capturas de pantalla.

> El fichero debe contener `"type": "service_account"`. Si abres el JSON y no lo ves, no es el fichero correcto.

### 3.3 `firebase_web_config.json` (login con Google/email)

1. Firebase Console → ⚙️ **Configuración del proyecto** → pestaña **General**.
2. Baja hasta **Tus apps**. Si no hay ninguna app web, pulsa el icono **`</>`**, ponle un
   nombre (p. ej. `subsonic-web`) y regístrala (no hace falta Hosting).
3. En *Configuración del SDK* elige **Config**. Verás algo así:
   ```js
   const firebaseConfig = {
     apiKey: "AIza...",
     authDomain: "subsonic-festival-941f5.firebaseapp.com",
     ...
   };
   ```
4. Copia `firebase_web_config.example.json` como `firebase_web_config.json` (en la misma
   carpeta que `main.py`) y pega los valores. **Ojo: es JSON**, así que las claves van entre
   comillas dobles (`"apiKey": "AIza..."`) y no hay coma después del último campo.
5. Reinicia el servidor. En `/login` ya aparecerán **Continuar con Google** y el formulario de email.

Si el fichero no existe, la página de login simplemente oculta esos botones y deja el acceso de prueba.

### 3.4 Configuración que ya debería estar hecha en la consola

Solo por si algo no funciona (ver [Problemas frecuentes](#13-problemas-frecuentes)):

- **Authentication → Sign-in method:** activados *Google* y *Correo electrónico/contraseña*.
- **Authentication → Settings → Dominios autorizados:** debe aparecer `localhost`.
- **Firestore Database:** creada (da igual el modo de reglas: el back-end usa el Admin SDK,
  que no pasa por las reglas de seguridad).

---

## 4. Arquitectura: cómo está hecho

### 4.1 Visión general

```
                 NAVEGADOR
   HTML (Jinja2) + Bootstrap + JS (fetch)  ──── Firebase Auth (solo login)
                     │  HTTP                          │ ID token
                     ▼                                ▼
 ┌─────────────────────────────────────────────────────────────────┐
 │  CONTROLLER   controller/controller.py   (FastAPI)              │
 │  · recibe la petición   · comprueba sesión y rol                │
 │  · llama al Model       · devuelve HTML (View) o JSON           │
 └───────────────┬───────────────────────────────┬─────────────────┘
                 │                               │
                 ▼                               ▼
 ┌───────────────────────────────┐   ┌──────────────────────────────┐
 │  MODEL  model/model.py        │   │  VIEW  view/view.py          │
 │  lógica de negocio            │   │  renderiza templates/*.html  │
 │  (comprar entrada, stats...)  │   └──────────────────────────────┘
 └───────────────┬───────────────┘
                 │ pide DAOs a una Factory (solo conoce la interfaz)
                 ▼
 ┌─────────────────────────────────────────────────────────────────┐
 │  InterfaceDAOFactory  (model/factory/interfaceDAOFactory.py)    │
 │        ├── FirebaseDAOFactory ──► Firebase*DAO ──► Firestore    │
 │        └── MemoryDAOFactory   ──► Memory*DAO   ──► memory_store │
 └─────────────────────────────────────────────────────────────────┘
        Los datos viajan entre capas como DTOs / strings JSON
```

### 4.2 Patrones aplicados (y dónde verlos)

| Patrón | Qué resuelve | Dónde está |
|---|---|---|
| **MVC** | Separar recepción de peticiones, lógica y presentación | `controller/`, `model/`, `view/` |
| **DAO** | Aislar el acceso a datos: cada entidad tiene un contrato (interfaz) y una o más implementaciones | `model/dao/interface*DAO.py` + `firebase/collection/` + `memory/` |
| **Abstract Factory** | Crear la familia completa de DAOs de un tipo (Firebase o memoria) sin que el Model sepa cuál | `model/factory/interfaceDAOFactory.py`, `firebaseDAOFactory.py`, `memoryDAOFactory.py` |
| **DTO** | Objetos simples para mover datos entre capas y serializarlos a JSON | `model/dto/*DTO.py` |

La regla de oro: **cada capa solo habla con la de debajo**. El controller nunca toca
Firestore, el Model nunca devuelve HTML y las plantillas nunca llaman a la base de datos.

### 4.3 Ejemplo completo: qué pasa al comprar una entrada

1. El cliente está en `/events/event_belgium` y pulsa **Comprar pase**.
2. El JavaScript de `event_detail.html` hace `postJSON("/tickets/buy", {pass_id: "pass1"})`.
   El navegador envía automáticamente la cookie `session_id`.
3. **Controller** (`buy_ticket`): busca la sesión con `_get_session()`, comprueba con
   `_has_role(session, "client", "admin")` y llama a `mymodelcomponent.buy_ticket(user_id, pass_id)`.
4. **Model** (`buy_ticket`): pide el pase al `passDAO` y el evento al `eventDAO`, construye
   un `TicketDTO` con nombre de evento, nombre de pase y precio, y se lo pasa al `ticketDAO`.
5. **DAO** (`FirebaseTicketDAO.create_ticket` o `MemoryTicketDAO.create_ticket`): añade
   `purchase_date` y `status="active"`, lo guarda y devuelve el id nuevo.
6. El controller responde `{"success": true, "ticket_id": "..."}`; el JS redirige a `/my-tickets`,
   que vuelve a pasar por Controller → Model → DAO → View para pintar la lista.

---

## 5. Estructura de carpetas

```
subsonic/
├── main.py                        # Punto de entrada: parsea --demo/--firebase y lanza uvicorn
├── settings.py                    # Configuración central (modo, rutas de credenciales, puerto)
├── requirements.txt               # Dependencias de Python
├── seed_data.py                   # Script manual: carga MÁS datos de ejemplo en Firestore
├── firebase_web_config.example.json  # Plantilla de la config web de Firebase
├── firebase_web_config.json       # (lo creas tú, NO se sube) config web real
├── .gitignore
│
├── requirements-dev.txt           # Dependencias para las pruebas (pytest, validadores OpenAPI)
├── openapi/                       # Práctica 1.2: un YAML OpenAPI 3.0.3 por componente (C1–C8)
├── tests/test_openapi.py          # Valida las specs y el contrato de la API implementada
│
├── controller/
│   ├── controller.py              # Rutas de las páginas HTML y del login
│   ├── api_v1.py                  # API JSON /api/v1 (implementa openapi/c8-gateway.yaml)
│   └── session.py                 # Sesiones y control de rol (compartido por HTML y API)
│
├── model/
│   ├── model.py                   # Fachada de negocio: elige la Factory y expone la lógica
│   ├── factory/
│   │   └── interfaceDAOFactory.py # Contrato de las factories
│   ├── dto/                       # Un DTO por entidad (+ una clase "lista" para serializar)
│   │   ├── userDTO.py  eventDTO.py  passDTO.py  ticketDTO.py  spaceDTO.py
│   │   └── artistDTO.py  songDTO.py  musicgenreDTO.py  merchDTO.py  merchOrderDTO.py
│   └── dao/
│       ├── interface*DAO.py       # Contratos: User, Event, Pass, Ticket, Space, Artist,
│       │                          #            Song, Musicgenre, Merch
│       ├── firebase/
│       │   ├── firebaseConnector.py    # Conexión a Firebase y acceso a colecciones
│       │   ├── firebaseDAOFactory.py   # Factory concreta de Firebase
│       │   ├── auto_seed.py            # Rellena Firestore con datos básicos si está vacío
│       │   ├── credentials.json        # (lo creas tú, NO se sube) clave de servicio
│       │   └── collection/firebase*DAO.py  # Implementaciones con Firestore
│       └── memory/
│           ├── memoryDAOFactory.py     # Factory concreta en memoria
│           ├── memoryDAO.py            # Implementaciones en memoria (todas en un fichero)
│           └── memory_store.py         # Los datos de prueba (dicts/listas de Python)
│
└── view/
    ├── view.py                    # Renderiza plantillas y define variables globales
    ├── static/
    │   ├── styles.css             # Tema oscuro "neón" de Subsonic
    │   ├── placeholder.svg        # Imagen de reserva si una imagen no carga
    │   └── vendor/bootstrap/      # Bootstrap 5.3 en local (funciona sin Internet)
    └── templates/                 # Plantillas Jinja2 (todas heredan de base.html)
        ├── base.html              # Layout: menú por rol, pie, carga de Firebase, helpers JS
        ├── index.html             # Portada + buscador de eventos
        ├── login.html             # Login Google/email + acceso de prueba
        ├── event_detail.html      # Evento: cartel + pases
        ├── artists.html, artist_detail.html  # Line-up, canciones y recomendaciones
        ├── tienda.html            # Pases agrupados por evento
        ├── merch.html             # Tienda de merchandising
        ├── spaces.html, space_detail.html    # Espacios y filtros
        ├── providers.html         # Página pública de proveedores
        ├── dashboard.html         # Inicio tras el login (cliente / proveedor)
        ├── my_tickets.html        # "Mis compras": entradas + pedidos de merch
        ├── provider_history.html  # "Mis espacios" del proveedor
        ├── profile.html           # Editar perfil
        ├── admin.html             # Panel del administrador
        ├── stats.html             # Estadísticas (admin)
        └── not_found.html         # Página 404
```

---

## 6. Back-end en detalle

### 6.1 `main.py` y `settings.py`

`main.py` convierte los flags en variables de entorno (`SUBSONIC_MODE`, `SUBSONIC_PORT`) y
lanza `uvicorn` con la app `controller.controller:app`. Se usan variables de entorno porque,
con la recarga automática, uvicorn crea un proceso hijo, y así el hijo también las ve.
Además hace `chdir` a su propia carpeta, así que da igual desde dónde lo lances.

`settings.py` centraliza todo lo configurable:

| Variable de entorno | Valores | Por defecto |
|---|---|---|
| `SUBSONIC_MODE` | `auto`, `firebase`, `memory` | `auto` |
| `USE_MEMORY` | `1` = alias antiguo de `SUBSONIC_MODE=memory` | — |
| `SUBSONIC_PORT` | número de puerto | `8000` |
| `ALLOW_DEMO_LOGIN` | `0` oculta y desactiva el acceso de prueba | `1` |

### 6.2 Controller (`controller/controller.py`)

- Crea la app FastAPI, monta `/static` y crea **una única instancia** de `Model` y de `View`.
- Está dividido en secciones comentadas: autenticación, vistas públicas, cliente, perfil,
  proveedor, administrador y API JSON.
- Convenciones:
  - Las rutas **GET** que devuelven páginas llaman a `myviewcomponent.get_xxx_view(request, data)`.
    Si hace falta login y no lo hay, **redirigen a `/login`**.
  - Las rutas **POST** reciben JSON (`data: dict`) y devuelven JSON `{"success": bool, ...}`.
    Si el rol no es válido devuelven **403** con `{"success": false, "error": "..."}`.
  - El `user_id` **siempre sale de la sesión**, nunca del cuerpo de la petición (así nadie
    puede comprar o editar en nombre de otro).
- Los helpers `_get_session`, `_has_role` y `_create_session` están al principio del fichero.

### 6.3 Model (`model/model.py`)

- En `__init__` elige la factory (ver sección 2) y obtiene un DAO por entidad
  (`self.userDAO`, `self.eventDAO`…).
- Expone métodos de negocio que **siempre devuelven strings JSON** (el controller hace `json.loads`).
- Algunos métodos solo delegan en el DAO (`get_events`); otros **combinan varios DAOs**:
  - `get_event_detail` → evento + pases + artistas resueltos.
  - `buy_ticket` → resuelve pase y evento y crea el `TicketDTO`.
  - `get_artist_recommendations` → artistas del mismo género y, si faltan, los que comparten evento.
  - `get_statistics` → agrega entradas, espacios, merch y usuarios (solo lectura).
  - `ensure_demo_user` → en modo Firebase crea `demo_client`/`demo_provider`/`demo_admin`
    en la colección `users` la primera vez que se usa el acceso de prueba.

### 6.4 DAOs y Factory

- Cada `interfaceXDAO.py` es una clase abstracta (`ABC`) con los métodos obligatorios.
- `FirebaseXDAO` recibe en su constructor la **colección** de Firestore que le toca
  (se la da la factory a través de `FirebaseConnector`).
- `MemoryXDAO` trabaja sobre los diccionarios de `memory_store.py`.
- **Ambas implementaciones devuelven exactamente el mismo formato JSON.** Si añades un
  método a una interfaz tienes que implementarlo en las dos; si no, Python da error al
  arrancar: *Can't instantiate abstract class…*.

### 6.5 DTOs

Cada DTO tiene atributos, *getters/setters* y un método `xxxdto_to_dict()`. Las clases en
plural (`EventsDTO`, `TicketsDTO`…) acumulan diccionarios y los serializan con
`xxxlist_to_json()`. Los DAOs de Firebase convierten cada documento con `_doc_to_dto(doc)`.

### 6.6 Autenticación con Firebase (cómo funciona el login real)

```
Navegador                         Firebase Auth             Back-end (FastAPI)
   │ signInWithPopup(Google) ───────►│
   │◄──────────── usuario + ID token │
   │ POST /login {token} ─────────────────────────────────────►│
   │                                                           │ auth.verify_id_token(token)
   │                                                           │ busca/crea users/{uid} (rol client)
   │◄──────────── Set-Cookie: session_id=<token aleatorio> ────│
```

El back-end **nunca** se fía de lo que diga el navegador sobre quién es: siempre verifica el
token con el Admin SDK (`FirebaseConnector.verify_token`).

---

## 7. Front-end en detalle

- **Renderizado en servidor:** cada ruta GET devuelve HTML ya construido con Jinja2. No hay
  framework de JS (ni React ni Vue).
- **Todas las plantillas heredan de `base.html`** con `{% extends "base.html" %}` y rellenan
  los bloques `title`, `content` y (opcional) `scripts`.
- **Todo lo que manda el controller llega en `data`**: `{{ data.events }}`, `{{ data.session.role }}`…
- **Variables globales** disponibles en cualquier plantilla (definidas en `view/view.py`):
  `app_mode`, `firebase_enabled`, `firebase_config`, `allow_demo_login`.
- **El menú cambia según el rol**: está en `base.html`, en el bloque `{% if role == ... %}`.
- **Acciones sin recargar la página** (comprar, cancelar, aprobar…): se usa el helper
  `postJSON(url, body)` definido en `base.html`, que hace un `fetch` POST con JSON y devuelve
  la respuesta ya parseada.
- **Estilos:** Bootstrap 5.3 (local) + `static/styles.css` con clases propias: `panel`, `chip`,
  `btn-neon`, `btn-ghost`, `card subsonic`, `hero`, `shop-hero`, `section-title`, `eyebrow`,
  `stat`, `bar`… Reutilízalas para que todo tenga el mismo aspecto.
- **Imágenes rotas:** todas las `<img>` llevan
  `onerror="this.onerror=null;this.src='/static/placeholder.svg'"`.

---

## 8. Base de datos

### 8.1 Colecciones de Firestore

| Colección | Id del documento | Campos | Notas |
|---|---|---|---|
| `users` | UID de Firebase Auth | `user_id, email, name, address, role, service_type, service_description` | Se crea sola en el primer login, con rol `client`. |
| `events` | `event_belgium`, `event_brasil`… | `name, date (YYYY-MM-DD), image, description, location, price, artists[], services[]` | `artists` guarda **ids** de artistas. |
| `passes` | automático | `event_id, name, price, services[], description` | Tipos de entrada de cada evento. |
| `tickets` | automático | `user_id, event_id, pass_id, event_name, pass_name, price, purchase_date, status` | Nombre y precio se copian al comprar (desnormalizado a propósito). |
| `artists` | `artist_nova`… | `name, musicgenre, image, description, spotify_id` | |
| `songs` | automático / `song_XX` | `title, author, album, musicgenre, duration, price, rating, release, artist_id, preview_url, created_at` | |
| `musicgenre` | `techno`… | `id, description` | |
| `spaces` | automático | `space_type, event_id, event_name, location, dimensions, size, price, status, included_services[], rented_by` | `rented_by` = `user_id` del proveedor. |
| `merch` | `merch1`… | `name, price, image, description, category, stock` | |
| `merch_orders` | automático | `user_id, merch_id, merch_name, price, quantity, purchase_date` | |

Firestore es NoSQL: **no hay claves foráneas ni JOINs**. Las "relaciones" se hacen guardando
ids (`event_id`, `artist_id`, `user_id`) y resolviéndolas en el Model.

### 8.2 Estados (máquinas de estados sencillas)

```
Entrada (ticket.status):
  active ──(cliente solicita)──► cancellation_requested ──(admin aprueba)──► cancelled
                                        └──────(admin rechaza)──► active

Espacio (space.status):
  free ──(proveedor solicita)──► requested ──(admin aprueba)──► rented
                                     └──────(admin rechaza)──► free  (rented_by = "")
```

### 8.3 Datos de ejemplo

- **`auto_seed.py`** se ejecuta **solo** al arrancar en modo Firebase y rellena cada colección
  **únicamente si está vacía** (nunca duplica ni borra).
- **`seed_data.py`** es un script manual con **más** datos (8 artistas, más canciones…):
  `python seed_data.py` (necesita `credentials.json` e Internet). Tampoco duplica.
- En **modo demo** los datos están en `model/dao/memory/memory_store.py`. Arranca con un par
  de entradas de ejemplo para que las estadísticas no salgan vacías.

Para **ver o editar** los datos de Firebase: Firebase Console → *Firestore Database*.

---

## 9. Usuarios, roles y sesiones

- **Hacer admin o proveedor a alguien (modo Firebase):** que inicie sesión una vez (se crea
  su documento en `users` con rol `client`); después, en Firestore → `users` → su documento,
  cambia el campo `role` a `admin` o `provider`. Tiene que **cerrar sesión y volver a entrar**.
- **Acceso de prueba** (`/demo-login/client|provider|admin`): entra como `demo_client`,
  `demo_provider` o `demo_admin`. Funciona en los dos modos (en Firebase crea esos usuarios la
  primera vez). Se desactiva con `ALLOW_DEMO_LOGIN=0`.
- **Sesiones:** se guardan en un diccionario en la memoria del servidor. La cookie
  `session_id` lleva un **token aleatorio** (no el id del usuario) y es `HttpOnly`. Duran 1 hora
  y **se pierden al reiniciar el servidor** (con la recarga automática, cada vez que guardas un
  `.py` tendrás que volver a entrar). Si en ASEE se separa la aplicación en varios servicios,
  habrá que llevarlas a un almacén compartido o usar tokens (JWT): buen punto para la memoria.

---

## 10. Rutas de la aplicación y API JSON

### 10.1 Páginas (HTML)

| Ruta | Rol | Descripción |
|---|---|---|
| `/` · `/events/search` | todos | Portada y búsqueda de eventos (nombre, desde, hasta) |
| `/events/{id}` | todos | Detalle de evento: cartel y pases |
| `/artists` · `/artists/{id}` | todos | Artistas; detalle con canciones y recomendaciones |
| `/tienda` · `/merch` | todos | Pases por evento · merchandising |
| `/spaces` · `/spaces/{id}` | todos | Espacios con filtros (tipo, tamaño, ubicación, precio) |
| `/providers` | todos | Proveedores y sus servicios |
| `/login` · `/demo-login/{rol}` | — | Login |
| `/dashboard` | con sesión | Inicio según rol (el admin va a `/admin`) |
| `/my-tickets` | client, admin | Entradas y pedidos de merch |
| `/profile` | con sesión | Editar perfil |
| `/provider/history` | provider, admin | Espacios solicitados/alquilados |
| `/admin` · `/admin/stats` | admin | Panel de gestión · estadísticas |

### 10.2 Acciones (POST, JSON)

| Ruta | Rol | Cuerpo |
|---|---|---|
| `/login` | — | `{"token": "<ID token de Firebase>"}` |
| `/logout` | — | — |
| `/tickets/buy` | client, admin | `{"pass_id": "..."}` |
| `/tickets/{id}/cancel` | dueño de la entrada | — |
| `/merch/buy` | client, admin | `{"merch_id": "...", "quantity": 1}` |
| `/profile/update` | con sesión | `{"name", "email", "address", "service_type", "service_description"}` |
| `/spaces/{id}/rent` | provider, admin | — |
| `/admin/cancellations/{id}/resolve` | admin | `{"approve": true/false}` |
| `/admin/rentals/{id}/resolve` | admin | `{"approve": true/false}` |

### 10.3 API JSON v1 (`/api/v1`)

La API JSON del gateway está implementada en `controller/api_v1.py` y cumple exactamente la
especificación `openapi/c8-gateway.yaml` (ver [sección 16](#16-práctica-12-especificaciones-openapi)).
Resumen de lo que ofrece:

| Grupo | Rutas | Rol |
|---|---|---|
| Autenticación | `POST /auth/session`, `POST /auth/demo-session`, `DELETE /auth/session` | público |
| Sistema | `GET /status` | público |
| Programación y catálogo | `GET /events`, `GET /events/{event_id}`, `GET /artists`, `GET /artists/{artist_id}` | público |
| Espacios y tienda | `GET /spaces`, `GET /spaces/{space_id}`, `GET /merch`, `GET /providers` | público |
| Compras | `POST /tickets`, `POST /tickets/{ticket_id}/cancellation`, `POST /orders` | client, admin |
| Alquileres | `POST /spaces/{space_id}/rentals` | provider, admin |
| Mi cuenta | `GET/PATCH /me`, `GET /me/tickets`, `GET /me/orders`, `GET /me/rentals` | con sesión |
| Administración | `GET /admin/users`, `GET /admin/cancellations`, `POST /admin/cancellations/{id}/resolution`, `GET /admin/rentals`, `POST /admin/rentals/{id}/resolution`, `GET /stats` | admin |

Errores siempre con el mismo formato: `{"success": false, "code": "NOT_FOUND", "error": "..."}` y
códigos 400 (datos no válidos), 401 (sin sesión), 403 (rol no permitido), 404 y 409 (estado no válido).

**Documentación interactiva: http://localhost:8000/docs.** Muestra la especificación diseñada
(no la que FastAPI deduce del código). Para probar: *Try it out* en `POST /auth/demo-session` con
`{"role": "client"}`; la cookie queda guardada y el resto de operaciones ya funcionan.

---

## 11. Relación con la Práctica 1 de ASEE

La Práctica 1 pide **definir y documentar** una arquitectura: los componentes en detalle, el
almacenamiento de información de cada uno y los intercambios de información entre ellos, todo
por escrito en **una memoria por grupo**. Así encaja lo que ya existe:

| Componente del enunciado | Qué hay ya en el código | Datos que usa | Ideas para ampliar |
|---|---|---|---|
| **1. Escaleta** (slots, espacios, pases…) | Eventos con fecha, cartel y servicios; pases por evento | `events`, `passes`, `artists`, `songs` | Slots con hora de inicio/fin por escenario, detección de solapes |
| **2. Espacios** (tipo, evento, lugar…) | Espacios por evento, filtros, alquiler con aprobación | `spaces` | Mapa del recinto, aforo, tipos de espacio como entidad propia |
| **3. Usuarios** (visitantes, clientes, proveedores…) | 4 roles, Firebase Auth, perfiles, entradas, merch | `users`, `tickets`, `merch_orders` | Roles de staff/artista, gestión de roles desde el panel admin |
| **4. Estadísticas, recomendaciones** | `/admin/stats` y `/api/v1/stats`; recomendaciones de artistas | Lee de todos, no guarda nada | Recomendar eventos según compras, histórico de ventas por día |
| **5. Front-end** (puede ser móvil) | Web responsive con Jinja2 + Bootstrap | — | App móvil consumiendo `/api/v1/...` |

Para la memoria os puede servir: el diagrama de la sección 4.1 (capas), la tabla de
colecciones de la 8.1 (almacenamiento), las rutas de la 10 (intercambios) y la 8.2 (estados).
Pensad también en cómo separaríais cada componente en un **servicio independiente** con su
propia base de datos, y qué pasaría con las sesiones y los datos compartidos (por ejemplo, hoy
`tickets` copia `event_name` precisamente para no depender del componente de eventos).

---

## 12. Cómo añadir una funcionalidad nueva (receta)

Ejemplo: añadir **slots de la escaleta** (`Slot`: artista, escenario, hora de inicio, hora de fin).

1. **DTO** → `model/dto/slotDTO.py` con atributos, getters/setters, `slotdto_to_dict()` y la clase `SlotsDTO`.
2. **Interfaz DAO** → `model/dao/interfaceSlotDAO.py` con los métodos (`get_slots_by_event`, `add_slot`…).
3. **Implementación Firebase** → `model/dao/firebase/collection/firebaseSlotDAO.py`
   y un `get_slot_collection()` en `firebaseConnector.py` (colección `slots`).
4. **Implementación en memoria** → clase `MemorySlotDAO` en `memoryDAO.py` y una lista `SLOTS` en `memory_store.py`.
5. **Factories** → método abstracto `getSlotDAO()` en `interfaceDAOFactory.py` e implementarlo en
   `FirebaseDAOFactory` y `MemoryDAOFactory`.
6. **Model** → `self.slotDAO = self.factory.getSlotDAO()` y los métodos de negocio.
7. **Controller** → la ruta GET (página) y/o POST (acción), con su control de rol.
8. **View** → método `get_xxx_view` en `view.py` y la plantilla en `templates/` (copia una parecida).
9. **Menú** → enlace en `base.html` para el rol que corresponda.
10. Prueba en **modo demo** y en **modo Firebase**, y documenta la nueva colección en este README.

---

## 13. Problemas frecuentes

| Síntoma | Causa / solución |
|---|---|
| `ModuleNotFoundError: No module named 'fastapi'` | No has activado el `venv` o no hiciste `pip install -r requirements.txt`. |
| `ModuleNotFoundError: No module named 'controller'` o `'settings'` | Estás lanzando uvicorn a mano desde otra carpeta. Usa `python main.py`. |
| Sale "MODO DEMO" aunque tengo `credentials.json` | Mira la línea anterior en la consola: fichero mal colocado, no es una clave de servicio o no hay Internet. Prueba `python main.py --firebase` para ver el error exacto. |
| `[Errno 10048]` / `Address already in use` | El puerto 8000 está ocupado (quizá tienes otro servidor abierto). Ciérralo o usa `--port 8080`. |
| No aparece el botón de Google | Falta `firebase_web_config.json` o tiene la `apiKey` vacía. Ver 3.3. |
| Google: `auth/unauthorized-domain` | Añade `localhost` en *Authentication → Settings → Dominios autorizados*. |
| Google: `auth/operation-not-allowed` | Activa el proveedor en *Authentication → Sign-in method*. |
| `auth/popup-blocked` | Permite las ventanas emergentes para `localhost`. |
| Login correcto en Google pero "Token no valido" | `credentials.json` y `firebase_web_config.json` son de **proyectos distintos**. |
| Me echa de la sesión al guardar un fichero | Normal: la recarga automática reinicia el servidor y las sesiones están en memoria. |
| He cambiado mi rol en Firestore y no lo noto | El rol se guarda en la sesión al entrar: cierra sesión y vuelve a entrar. |
| Las imágenes salen con un degradado morado | No hay Internet (picsum.photos). Es el `placeholder.svg`; todo correcto. |
| Tablas con fondo blanco | El navegador tiene el CSS antiguo en caché: `Ctrl + F5`. |

---

## 14. Normas del equipo (git y seguridad)

- **Nunca** subas `credentials.json` ni `firebase_web_config.json`. Antes de cada commit
  revisa `git status`; si alguno aparece, algo va mal con el `.gitignore`.
- Si una clave se sube por error: bórrala del repositorio **y revócala** (*Google Cloud Console →
  IAM y administración → Cuentas de servicio → Claves*) y genera otra. Borrarla del repo no
  basta: sigue en el historial.
- No subas la carpeta `venv/` ni `__pycache__/`.
- Trabajad en ramas (`git checkout -b feature/escaleta`) y haced *pull request* a `main`.
- Si cambias los datos de ejemplo, cámbialos **en memoria y en `auto_seed.py`** para que los
  dos modos se parezcan.

---

## 15. Qué cambió respecto a la versión de PI

Se han **eliminado** las funcionalidades que se hicieron solo para las defensas de PI, con
sus rutas, plantillas, DTOs, DAOs y colecciones: sponsors, canciones recientes, ranking de
artistas, bandas por escenario, músicos por banda, detalle de evento con músicos, totales de
caché, tareas de mantenimiento, productos de proveedores, accesos a zonas y la plantilla de
ejemplo para la defensa. Si en Firestore quedan colecciones como `sponsors`, `bands`,
`musicians`, `maintenance_tasks`, `provider_products` o `accesses`, se pueden borrar desde la consola.

Se ha **añadido o mejorado**:

- Selección de modo robusta (`--demo`, `--firebase`, auto con comprobación de conexión) y `settings.py`.
- La config web de Firebase sale del HTML (`firebase_web_config.json`); si no existe, el login
  con Google se oculta en vez de romper la página.
- Sesiones con token aleatorio en la cookie (antes la cookie era el propio id del usuario).
- Acceso de prueba coherente: cada rol tiene su propio usuario y perfil (antes proveedor y
  admin veían el perfil del cliente), y también funciona en modo Firebase.
- Panel de **estadísticas** para el admin y **recomendaciones** de artistas (componente 4).
- **API JSON** en `/api/v1/...` y documentación en `/docs` (ver sección 16).
- "Mis compras" incluye los pedidos de merch; el proveedor ve el estado de sus solicitudes;
  dashboard con resumen por rol; página 404; eventos ordenados por fecha; los filtros de
  espacios ya no fallan con campos vacíos; tablas del panel admin corregidas para el tema oscuro.

---

## 16. Práctica 1.2: especificaciones OpenAPI

La segunda parte de la Práctica 1 pide definir con **OpenAPI** los microservicios de cada
componente: endpoints, métodos, códigos de respuesta y esquemas de los objetos que se envían y
reciben, con **un fichero YAML por componente**. Están en la carpeta `openapi/`:

| Fichero | Componente | Puerto previsto | Qué define |
|---|---|---|---|
| `c1-usuarios.yaml` | C1 Usuarios e identidad | 8001 | Verificación de tokens, perfil, **foto de perfil**, **métodos de pago** tokenizados, proveedores, roles |
| `c2-escaleta.yaml` | C2 Escaleta | 8002 | Eventos, actuaciones (slots) y escaleta por día y escenario, con reglas de solape |
| `c3-catalogo.yaml` | C3 Catálogo artístico | 8003 | Artistas, canciones y géneros |
| `c4-espacios.yaml` | C4 Espacios | 8004 | Espacios, filtros, solicitudes de alquiler y su resolución |
| `c5-entradas.yaml` | C5 Venta de entradas | 8005 | Abonos, compra de entradas, QR y cancelaciones |
| `c6-merchandising.yaml` | C6 Merchandising | 8006 | Productos, stock y pedidos |
| `c7-analitica.yaml` | C7 Analítica | 8007 | Estadísticas, recomendaciones e ingesta de eventos de dominio |
| `c8-gateway.yaml` | C8 Front-end y API Gateway | 8000 | API pública que usa la web/app; **implementada** en el proyecto |

### Cómo están hechas

- **OpenAPI 3.0.3**, cada fichero autocontenido (se abre tal cual en el editor).
- Todas comparten convenciones: prefijo `/api/v1`, esquema de error común `Error`, respuestas
  reutilizables (`BadRequest`, `Unauthorized`, `Forbidden`, `NotFound`, `Conflict`,
  `UnprocessableEntity`), `operationId` en cada operación y ejemplos que cumplen su esquema.
- Seguridad: C1–C7 usan `bearerAuth` (token que reenvía el gateway); C8 usa `cookieAuth`
  (cookie `session_id`). Las operaciones públicas llevan `security: []`.
- Extensiones propias (`x-...`) para enlazar con la memoria: `x-component`, `x-roles` (roles
  permitidos), `x-internal` (llamada entre componentes), `x-estado: nuevo` (definido pero aún no
  implementado en el código), `x-domain-events-published/consumed` y, en el gateway, `x-backend`
  (a qué operación de qué componente delega).
- Los identificadores de reglas (RN-C#-##), interacciones (I-##) y eventos (EV-##) son los de la
  memoria de la Práctica 1, así que ambos documentos se pueden leer juntos.

### Cómo verlas y probarlas

1. **Desde el proyecto:** arranca con `python main.py --demo` y abre
   **http://localhost:8000/api-docs** (hay un enlace "API (OpenAPI)" en el pie de todas las
   páginas). Desde ahí se ve cada especificación con Swagger UI o se descarga el YAML.
2. **La del gateway se puede ejecutar:** http://localhost:8000/docs → `POST /auth/demo-session`
   → *Try it out* con `{"role": "client"}` → prueba cualquier otra operación.
3. **Con las herramientas de clase:** abre el YAML en https://editor.swagger.io
   (*File → Import file*) o valídalo en https://validator.swagger.io.
4. **Generar código** (skeletons de servidor o clientes) con OpenAPI Generator, por ejemplo el
   esqueleto FastAPI de un microservicio:
   ```bash
   npx @openapitools/openapi-generator-cli generate -i openapi/c5-entradas.yaml \
       -g python-fastapi -o generated/c5-entradas
   ```

### Pruebas automáticas

```bash
pip install -r requirements-dev.txt
python -m pytest -v tests
```

Comprueban que las 8 especificaciones son válidas, que todos sus ejemplos cumplen los esquemas
y que la API implementada cumple el **contrato** de `c8-gateway.yaml`: que existen todas sus
operaciones y que cada respuesta devuelve un código documentado y un cuerpo que cumple su esquema.
**Si cambias la API o el YAML, ejecútalas**: si no coinciden, fallan y te dicen dónde.

### Si hay que cambiar una especificación

Edita el YAML (mejor en editor.swagger.io, que avisa de los errores al momento), valida con las
pruebas y, si el cambio afecta a un componente, actualiza también su ficha en la memoria.
Recuerda que el **diseño va primero** (*API first*): primero se cambia el contrato y después el código.

