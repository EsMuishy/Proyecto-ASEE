# Modelo de datos en Firestore (Práctica 2, semana 2)

Los 8 microservicios usan **el mismo proyecto de Firebase que PI** (`subsonic-festival-941f5`),
pero cada colección tiene **un único dueño**: solo ese microservicio la lee y la escribe
(memoria 5.1 y 5.2). Si un microservicio necesita datos de otro, los pide por su API o usa una
réplica propia que mantiene con los eventos de dominio.

La aplicación de PI (`subsonic/`) sigue usando la misma base de datos, así que **solo se añaden
campos**: no se renombra ni se borra nada de lo que ya usa PI.

## 1. Preparar la base de datos (una sola vez)

La base de datos de PI no tenía los campos nuevos de la Práctica 1 (`status`, `version`,
`quota`...). El script `migrar_firebase.py` los añade:

```
servicios\.venv\Scripts\activate
python servicios\migrar_firebase.py            (simulación: dice lo que haría)
python servicios\migrar_firebase.py --aplicar  (lo escribe)
```

- Solo **añade** campos y documentos; nunca cambia un valor que ya existe ni borra nada.
- Se puede ejecutar las veces que haga falta: la segunda vez dice que no hay nada que cambiar.
- Los valores que no encajan con los YAML (por ejemplo, un `space_type` que no existe) no se
  cambian solos: salen como **avisos** para corregirlos a mano en la consola de Firebase.
- `--cupo N` fija el cupo de los abonos que no lo tienen (500 por defecto).

Solo lo tiene que ejecutar **una persona del grupo**: la base de datos es la misma para todos.
**Ya se aplicó el 20/10/2026**; solo hace falta volver a ejecutarlo si se meten datos a mano a los que
les falten campos.

## 2. Colecciones de cada microservicio

**Nuevo** = no existía en PI; se crea sola la primera vez que el microservicio escribe.
**Migración** = lo añade `migrar_firebase.py` a los documentos de PI.

### C1 Usuarios

| Colección | Clave | Campos |
|---|---|---|
| `users` | `user_id` (UID de Firebase Auth) | `email`, `name`, `address`, `role`, `photo_url`, `service_type`, `service_description`, `recommendations_opt_in`, `created_at`, `version`; `claim_pendiente` (interno) |
| `users/{id}/payment_methods` (nuevo) | `payment_method_id` | `type`, `brand`, `last4`, `exp_month`, `exp_year`, `holder`, `is_default` |
| `outbox_c1` (nuevo) | `event_uuid` | sobre del evento de dominio (EV-01, EV-02, EV-16) |

La foto de perfil va a **Firebase Storage** (`users/{user_id}/photo`) y el rol se copia como
claim `role` en **Firebase Authentication**.

### C2 Escaleta

| Colección | Clave | Campos |
|---|---|---|
| `events` | `event_id` (p. ej. `event_belgium`) | los de PI + `status` (migración: `published`, o `finished` si la fecha ya pasó), `end_date` (migración: igual que `date`) y `version` (migración: 1) |
| `slots` (nuevo) | `slot_id` | `event_id`, `stage_id`, `artist_id`, `artist_name`, `start`, `end`, `status`, `version` |
| `outbox_c2` (nuevo) | `event_uuid` | EV-03, EV-04, EV-05, EV-15, EV-17 |

### C3 Catálogo

| Colección | Clave | Campos |
|---|---|---|
| `artists` | `artist_id` | los de PI + `status` (migración: `active`) y `version` (migración: 1) |
| `songs` | id automático = `song_id` (las nuevas, `song_xxxxxxxx`) | igual que en PI |
| `musicgenre` | id automático en PI, `genre_id` en los nuevos | `id`, `description` + `genre_id` (migración: copia de `id`) |
| `artist_slots` (nuevo) | `artist_id` | `slots` (`slot_id → {status, version}`), `updated_at`; réplica que mantienen EV-04 y EV-05 de C2 |
| `outbox_c3` (nuevo) | `event_uuid` | EV-06 |

Ojo: PI guarda en `musicgenre` de artistas y canciones el **nombre** del género (`Techno`),
y la API de C3 usa el **identificador** (`techno`). El DAO de Firebase de C3 lo traduce al
leer (busca el nombre en `musicgenre`) y al escribir guarda otra vez el nombre, para que la
web de PI siga mostrándolo igual. Un género que no esté en `musicgenre` sale tal cual.

### C4 Espacios

| Colección | Clave | Campos |
|---|---|---|
| `spaces` | id automático = `space_id` | los de PI + `capacity` (migración: null) y `version` (migración: 1) |
| `rentals` | `rental_id` | `space_id`, `provider_id`, `status`, `requested_at`, `provider_comment`, `resolved_at`, `comment`, `resolved_by`, `version`. La migración crea una por cada espacio que en PI estaba `requested` o `rented` |
| `event_refs_c4` | `event_id` | `name`, `date`, `end_date`, `location`, `status`, `version`, `updated_at`; réplica de los eventos de C2 (la migración la llena con los eventos actuales) |
| `outbox_c4` (nuevo) | `event_uuid` | EV-07, EV-08, EV-09, EV-18 |

### C5 Entradas

| Colección | Clave | Campos |
|---|---|---|
| `passes` | id automático = `pass_id` | los de PI + `quota` (migración: `--cupo`) y `version` |
| `passes/{id}/shards` | `0` … `19` | `quota`, `sold`: el cupo repartido en 20 fragmentos (ADR-18). `available` = suma de `quota − sold` |
| `tickets` | id automático = `ticket_id` | los de PI + `event_date`, `shard_id`, `qr_code`, `version` |
| `event_refs_c5` | `event_id` | igual que `event_refs_c4`, pero es de C5 |
| `outbox_c5` (nuevo) | `event_uuid` | EV-10, EV-11, EV-12, EV-19 |

### C6 Merchandising

| Colección | Clave | Campos |
|---|---|---|
| `merch` | `merch_id` (`merch1`…) | los de PI + `version` |
| `merch_orders` | id automático = `order_id` | los de PI + `total` (migración: `price × quantity`) y `version` |
| `outbox_c6` (nuevo) | `event_uuid` | EV-13, EV-14 |

### C7 Analítica (todo nuevo, se llena con los eventos)

| Colección | Clave | Campos |
|---|---|---|
| `stats_event_sales` | `event_id` | `tickets_sold`, `tickets_cancelled`, `revenue`, `quota_total`, `updated_at` |
| `stats_spaces`, `stats_merch` | `event_id` / `merch_id` | ocupación de espacios y ventas de cada producto |
| `user_affinity` | `user_id` | `genres` (solo usuarios con `recommendations_opt_in`) |
| `processed_events` | `event_uuid` | eventos ya procesados (idempotencia, RN-C7-02) |

### C8 Gateway

`user_sessions` y `role_revocations` (sesiones y revocaciones de rol). Pueden vivir en memoria
del proceso o en Firestore; no tienen datos de negocio.

### Colecciones que no usa nadie

`bands` y `sponsors` eran restos antiguos que no usaban ni PI ni los YAML. Ya se han borrado.

### Un cambio de nombre respecto a los YAML

Los YAML de C4 y C5 llaman a su réplica de eventos `event_refs`. Como las dos viven en el mismo
proyecto de Firestore y cada colección tiene un solo dueño, se llaman `event_refs_c4` y
`event_refs_c5`, igual que los `outbox_cN`. Si algún día cada microservicio tiene su propia base
de datos, se pueden volver a llamar `event_refs` sin tocar nada más que el DAO.

## 3. Cómo escribir los DAO de Firebase de tu microservicio

Todos los microservicios tienen ya `dao/firebase/firebaseConnector.py` (la conexión) y
`tests/firestore_falso.py` (un Firestore de mentira para las pruebas). C1, C3, C4, C5 y C6 ya
tienen sus DAO de Firebase: cualquiera sirve de ejemplo (C1 es el más corto y C5 el que usa
fragmentos).

1. Crea `dao/firebase/firebaseDAO.py` con una clase por interfaz DAO. Cada una recibe el
   conector en el constructor y usa `conector.coleccion("nombre")`.
2. Si un cambio publica un evento de dominio, guarda el cambio y el evento en `outbox_cN`
   **en la misma transacción** (ADR-13):

   ```python
   def cambio(transaccion):
       ref = self.conector.coleccion("artists").document(artist_id)
       datos = ref.get(transaction=transaccion).to_dict()     # primero se lee
       nuevos = {**cambios, "version": datos["version"] + 1}    # ADR-17
       transaccion.update(ref, nuevos)                          # después se escribe
       evento = evento_dominio("C3", "ArtistaActualizado", artist_id, nuevos["version"], {...})
       transaccion.set(self.conector.coleccion("outbox_c3").document(evento["event_uuid"]), evento)
   self.conector.transaccion(cambio)
   ```

   `evento_dominio()` está en `impl/comun.py` de todos los microservicios. El publicador
   (`impl/publicador.py`, semana 3) lee los pendientes con `get_pending()` del OutboxDAO y,
   cuando todos los consumidores los han recibido, les añade `published_at` con
   `mark_published()`. No se borran: el outbox queda como historial.
3. Crea `dao/firebase/firebaseDAOFactory.py` (devuelve tus DAO de Firebase) y haz que
   `dao/factory.py` la use cuando `SUBSONIC_MODE=firebase`, como en C1.
4. Prueba los DAO con el Firestore falso (ver `c1_usuarios/tests/test_firebase_c1.py`):
   `FirebaseDAOFactory(ConectorFalso())` funciona sin Internet ni clave.
5. Comprueba que leen bien los datos reales con `python servicios\comprobar_firebase.py cN`
   (añade tu microservicio a la lista `COMPROBACIONES` del script; solo lee).
6. Arranca contra la base de datos real con `python servicios\arrancar.py cN --firebase`.

Los documentos que vienen de PI pueden no tener los campos nuevos o tener `""` en vez de
`null`: al leer, rellena los que falten con su valor por defecto (mira `a_user()` en C1).
