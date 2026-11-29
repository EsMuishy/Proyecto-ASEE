# Subsonic Festival — Especificaciones OpenAPI (Práctica 1.2, ASEE 2026/27)

Un fichero **OpenAPI 3.0.3** por cada componente de la arquitectura definida en la memoria de la
Práctica 1 (**versión 1.2**). Cada fichero es autocontenido y se puede abrir directamente en
https://editor.swagger.io o validar en https://online.swagger.io/validator.

| Fichero | Componente | Puerto | Operaciones | Versión |
|---|---|---|---|---|
| c1-usuarios.yaml | C1 · Usuarios e identidad (perfiles, foto de perfil, métodos de pago, roles) | 8001 | 14 | 1.2.0 |
| c2-escaleta.yaml | C2 · Escaleta (eventos y actuaciones) | 8002 | 10 | 1.2.0 |
| c3-catalogo.yaml | C3 · Catálogo artístico (artistas, canciones, géneros) | 8003 | 14 | 1.2.0 |
| c4-espacios.yaml | C4 · Espacios (recinto y alquileres) | 8004 | 11 | 1.2.0 |
| c5-entradas.yaml | C5 · Venta de entradas (abonos, entradas, cancelaciones) | 8005 | 12 | 1.2.0 |
| c6-merchandising.yaml | C6 · Merchandising (productos, stock, pedidos) | 8006 | 10 | 1.2.0 |
| c7-analitica.yaml | C7 · Analítica (estadísticas, recomendaciones, eventos de dominio) | 8007 | 6 | 1.2.0 |
| c8-gateway.yaml | C8 · Front-end y API Gateway (API pública para la web y la app) | 8000 | 28 | 1.2.0 |

Los identificadores RN-C#-## (reglas de negocio), I-## (interacciones), EV-## (eventos de dominio),
ADR-## (decisiones), QAS-## (escenarios de calidad) y A-## (ajustes, sección 9.2) remiten a la
versión 1.2 de la memoria: fichas de componentes en la sección 4, ciclos de vida en la 4.9, interacciones en la 6.3,
eventos de dominio en la 6.4, garantías de entrega en la 6.5, seguridad en la 7 y decisiones en la 8.

## Convenciones comunes

- **Rutas:** prefijo `/api/v1` y un puerto por microservicio (8001–8007); el gateway usa el 8000.
  Cada fichero de C1–C7 tiene dos servidores: el propio microservicio y su ruta a través del gateway
  (`/api/v1/c1` … `/api/v1/c7`). C8 es el único componente expuesto a Internet (ADR-04): define sus
  propias operaciones (sesión, composición de pantallas y acciones de cada rol) y encamina el resto de
  operaciones no internas de C1–C7 tras aplicar la autenticación y la matriz de permisos.
- **Errores:** esquema común `Error` (`success`, `code`, `error`, `details`) con los códigos del
  Anexo B de la memoria. El campo `code` toma los valores `VALIDATION_ERROR`, `UNAUTHENTICATED`,
  `FORBIDDEN`, `NOT_FOUND`, `CONFLICT`, `INTERNAL_ERROR` y `SERVICE_UNAVAILABLE`. No se usa 422:
  - **400** cuando los datos de la petición no son válidos (falta un campo, `end` no es posterior
    a `start`, tipo de evento de dominio no admitido…);
  - **409** cuando la operación choca con el estado actual (espacio no libre, solape, cupo o stock
    agotado, evento no a la venta, transición de estado no permitida, evento finalizado, evento que
    todavía no ha llegado a una réplica…);
  - **503** cuando no responde un componente del que depende la operación (no se ha hecho ningún
    cambio).

  Cuando un mismo código tiene varias causas, la respuesta incluye un ejemplo de cada una
  (`examples`). Las peticiones `PATCH` exigen al menos un campo (`minProperties: 1`).
- **Comunicación síncrona:** cada operación que llama a otro componente lo indica en su descripción
  como **comunicación síncrona de tipo consulta** (pide datos) o **de tipo comando** (pide que se
  haga algo), con el formato `Origen → Destino · MÉTODO /ruta` y la interacción (I-##) de la
  memoria. Las que no llaman a nadie lo dicen expresamente. El grafo síncrono no tiene ciclos (P7):
  C1, C3, C4, C5 y C6 no llaman a nadie; C2 llama a C3 y C4 (I-05, I-06); C7 a C2 y C3 (I-12); C8 a
  todos.
- **Eventos de dominio:**
  - Cada componente declara los que publica y los que consume (`x-domain-events-published` y
    `x-domain-events-consumed`). Los consumidores los reciben en `POST /domain-events`, que responde
    **204** (Anexo B), también ante un duplicado o una versión ya aplicada, porque es idempotente.
  - Sobre común (memoria 6.4): `event_uuid`, `type`, `version` (del contrato), `occurred_at`,
    `source`, `aggregate_id`, `aggregate_version` y `data`. El campo `type` determina el esquema de
    `data` (discriminador), con los campos de la tabla 6.4.
  - **Publicación fiable (ADR-13):** el productor escribe el evento en su `outbox_cN` en la misma
    transacción que el cambio y un publicador lo entrega al menos una vez (6.5).
  - **Orden por versión (ADR-17):** las réplicas aplican un cambio solo si su `aggregate_version` es
    mayor que la versión guardada (en `artist_slots`, por slot). C7 descarta duplicados por
    `event_uuid`. `occurred_at` es solo informativo.
  - Los esquemas de los eventos que comparten varios consumidores (sobre, EV-02, EV-03, EV-04,
    EV-05, EV-15, EV-17) son idénticos en todos los ficheros.
- **Esquemas:** todos los atributos están descritos; los identificadores de otro componente indican
  a quién pertenecen (p. ej. `event_id` pertenece a C2 y en C5 se usa solo como referencia). Los
  campos `version` de usuarios, eventos y actuaciones son de solo lectura (`readOnly`).
- **Seguridad:**
  - En el gateway, `cookieAuth` (sesión web) o `bearerAuth` con el ID token de Firebase para la app
    móvil (ADR-08). El token Bearer se verifica localmente con el claim `role` y la lista de
    revocaciones de C8 (RN-C8-05, ADR-15). Su receptor de eventos usa `brokerAuth`, la credencial
    interna del publicador o del broker.
  - En los componentes internos, `bearerAuth` representa el contexto de seguridad `{user_id, role}`
    que construye C8 y propaga en cada llamada, de modo que ningún componente vuelve a consultar el
    rol a C1 (memoria 7.2 y ADR-11).
  - Las operaciones públicas declaran `security: []`. Las de **autenticación opcional** declaran
    `security: [{}, {bearerAuth: []}]`: un visitante solo ve lo publicado y el administrador también
    los borradores (RN-C2-05). Son `GET /events`, `GET /events/{event_id}`,
    `GET /events/{event_id}/slots`, `GET /events/{event_id}/lineup` y `GET /slots/{slot_id}` de C2;
    `GET /spaces` y `GET /spaces/{space_id}` de C4; y `GET /events/{event_id}/passes` de C5.
- **Extensiones:**
  - `x-component`: componente de la memoria;
  - `x-roles`: roles que admite la operación;
  - `x-internal`: llamada entre componentes, no expuesta a través del gateway;
  - `x-backend` (gateway): operación del componente a la que delega;
  - `x-domain-events-published` y `x-domain-events-consumed`.

## Mapa de eventos de dominio

| Evento | Productor | Consumidores |
|---|---|---|
| EV-01 UsuarioRegistrado | C1 | C7 |
| EV-02 RolCambiado | C1 | C7, C8 |
| EV-03 EventoPublicado | C2 | C4, C5, C7 |
| EV-04 SlotProgramado | C2 | C3, C7 |
| EV-05 SlotModificado | C2 | C3, C7 |
| EV-06 ArtistaActualizado | C3 | C7 |
| EV-07 AlquilerSolicitado · EV-08 EspacioAlquilado · EV-09 AlquilerRechazado | C4 | C7 |
| EV-10 EntradaVendida · EV-11 CancelacionSolicitada · EV-12 EntradaCancelada | C5 | C7 |
| EV-13 PedidoRealizado · EV-14 StockAgotado | C6 | C7 |
| EV-15 EventoModificado | C2 | C4, C5, C7 |
| EV-16 PreferenciasPrivacidadCambiadas | C1 | C7 |
| EV-17 EventoCreado | C2 | C4, C5 |
| EV-18 EspacioActualizado | C4 | C7 |
| EV-19 AbonoActualizado | C5 | C7 |

## Decisiones respecto a la memoria

- **Preparación de eventos en borrador (ADR-16).** Al crear un evento, C2 publica EV-17 y C4 y C5 lo
  añaden a su réplica `event_refs`. Así se pueden crear escenarios y espacios (C4), abonos (C5) y
  actuaciones (C2) mientras el evento está en `draft`. Las solicitudes de alquiler y la venta de
  entradas solo se admiten en eventos `published`, y nada se modifica en eventos `finished`.
- **Ciclos de vida (memoria 4.9).** `PATCH /events/{event_id}` solo admite la transición `draft` →
  `published`; el paso a `finished` lo hace la tarea diaria de C2 y no hay vuelta atrás (RN-C2-07).
  Las actuaciones siguen `scheduled` → `confirmed` → `cancelled` (RN-C2-08). Cualquier otra
  transición responde 409.
- **No se borran datos que otros componentes replican o agregan.** No existen
  `DELETE /events/{event_id}` (C4 y C5 conocen los borradores por EV-17),
  `DELETE /slots/{slot_id}` (una actuación se cancela con `PATCH status: cancelled`, como dice la
  memoria), `DELETE /spaces/{space_id}` (dejaría actuaciones de C2 apuntando a un escenario
  inexistente) ni `DELETE /passes/{pass_id}` (C7 perdería el cupo total; para dejar de vender un
  abono se fija `quota` igual a las entradas vendidas). Sí se pueden eliminar canciones y productos
  de merchandising, porque ningún otro componente depende de ellos.
- **Venta sin dependencias síncronas (ADR-14).** C5 valida el estado y la fecha del evento con su
  réplica `event_refs` y no llama a C2 (la interacción I-07 está retirada, igual que
  `GET /events/{event_id}/summary` de C2). Si la réplica todavía no tiene el evento, responde 409.
- **Cupo repartido en fragmentos (ADR-18).** Todo abono tiene cupo (`quota` obligatoria); la compra
  bloquea un solo fragmento y la entrada guarda su `shard_id` para devolver la plaza al cancelar.
- **Rol como custom claim (ADR-15).** `POST /auth/verify` (C1) solo se usa cuando un Bearer no trae
  el claim `role` porque el usuario acaba de registrarse desde la app: lo da de alta como `client`.
  `PATCH /users/{user_id}/role` sigue la secuencia del escenario E-05: transacción con EV-02, claim y
  revocación de tokens en Firebase Authentication (I-16) e invalidación de sesiones en C8.
- **Consultas en lote.** `GET /artists?ids=…` (C3) permite a C8 componer el detalle de un evento
  (I-04) y a C7 completar sus recomendaciones (I-12) con una sola llamada. Si C2 no responde, C7
  devuelve las recomendaciones por género, sin las de evento compartido.
- **`/resolution` en lugar de `/resolve`.** Las rutas de resolución usan un sustantivo
  (`POST /rentals/{rental_id}/resolution`, `POST /tickets/{ticket_id}/cancellation/resolution`),
  porque una URL REST nombra recursos y no verbos, como recoge la memoria (9.4).
- **Foto de perfil y métodos de pago (C1).** No están en la memoria de la Práctica 1, pero los pide
  el enunciado de la Práctica 1.2. Los métodos de pago se guardan para una futura pasarela de pago,
  que queda fuera del alcance (memoria, 1.3): por eso las compras de C5 y C6 no reciben un método de
  pago.
- **Copias de datos de otros componentes (memoria 5.4).** `Ticket.event_name` y `Ticket.event_date`
  (C5) son copias históricas tomadas de `event_refs` al comprar; un cambio posterior de la fecha del
  evento no las modifica. `Slot.artist_name` (C2) es la copia que devuelve C3 al validar el artista
  (I-06).
- **`GET /users/{user_id}` (C1)** la usan el administrador, a través del gateway, y C8 para componer
  respuestas.
- **Gateway según el diseño (ADR-04, ADR-12).** Comprar entradas, hacer pedidos y consultar las
  compras propias se reserva al rol `client`, y solicitar alquileres al rol `provider`: el
  administrador gestiona y resuelve, pero no compra ni alquila. Los alquileres se resuelven por
  `rental_id` (`POST /admin/rentals/{rental_id}/resolution`), porque `rentals` es la fuente de verdad
  (RN-C4-05). El acceso de demostración (`POST /auth/demo-session`) solo existe en modo demostración y
  en otro caso responde 404 (RN-C8-06, ADR-09).

## Cambios de la versión 1.2.0

La versión 1.1.0 seguía la memoria v1.1. La 1.2.0 aplica los cambios de la memoria v1.2 (sección 9.4):

- **Todos (C1–C7):** sobre de eventos con `aggregate_id` y `aggregate_version` (ADR-17); publicación
  mediante outbox (ADR-13); `POST /domain-events` responde 204 en lugar de 202; el código de error
  `BAD_REQUEST` pasa a `VALIDATION_ERROR` (Anexo B).
- **C1:** claim `role` en el alta y en el cambio de rol (I-16, ADR-15); `POST /auth/verify` da de
  alta al usuario en lugar de responder 404; campo `version` en `User`.
- **C2:** publica EV-17; admite actuaciones en eventos `draft` (ADR-16); `price` y `version` en
  `Event`; `version` en `Slot`; transiciones de estado con 409; lectura de actuaciones y escaleta con
  autenticación opcional; se retiran `DELETE /events/{event_id}`, `DELETE /slots/{slot_id}` (la
  cancelación pasa a `PATCH`) y `GET /events/{event_id}/summary`.
- **C3:** EV-04 y EV-05 con los campos de la tabla 6.4 (EV-05 con `previous_artist_id`); réplica
  `artist_slots` con versión por slot y estado `moved` (RN-C3-04); EV-06 también en el alta; filtro
  `ids` en `GET /artists`.
- **C4:** consume EV-17; publica EV-18; espacios en eventos `draft`; lectura con autenticación
  opcional; `resolved_by` y `provider_comment` en `Rental`; comentarios de solicitud y de resolución de
  500 caracteres como máximo; se retira `DELETE /spaces/{space_id}`.
- **C5:** réplica `event_refs` y `POST /domain-events` (EV-17, EV-03, EV-15); se retira I-07 y con
  ella los 503; publica EV-19; cupo obligatorio y fragmentado; `shard_id` en `Ticket`; se retira
  `DELETE /passes/{pass_id}`.
- **C6:** pedido, stock y eventos en la misma transacción con outbox.
- **C7:** consume EV-18 y EV-19; `quota_total` y ocupación en `EventStats`; las recomendaciones
  consultan a C2 y C3 (I-12).
- **C8:** describe el gateway que define la memoria: roles según la ADR-12, resolución de alquileres
  por `rental_id` (con `Rental` y `RentalDetail`), mensaje opcional del proveedor al solicitar un
  alquiler (`provider_comment`), `bearerAuth` según la ADR-15, receptor
  `POST /domain-events` de EV-02, acceso de demostración limitado al modo demostración, consulta de
  artistas en lote en el detalle de evento y esquemas alineados con C1, C4 y C5 (`event_date` en
  `Ticket`, cupo obligatorio en `Pass`, consentimiento en `User` y `UserUpdate`).
- **Todos:** las especificaciones describen el diseño y no el estado de ninguna implementación; se
  retiran las extensiones `x-estado`, `x-ajuste-pendiente` y `x-roles-objetivo`.

## Validación

Las 8 especificaciones superan `openapi-spec-validator` y Spectral (reglas `spectral:oas`, sin
errores ni avisos), y todos sus ejemplos (`example` y `examples`) cumplen su esquema. También se ha
comprobado que los productores y consumidores de cada evento coinciden con la tabla 6.4 de la
memoria y que cada llamada síncrona citada en una descripción existe en el fichero del componente de
destino.

Las pruebas de `tests/test_openapi.py` (desde `subsonic/`: `python -m pytest tests`) repiten estas
comprobaciones y contrastan `c8-gateway.yaml` con la API implementada en `/api/v1`: cada respuesta
debe tener un código documentado y cumplir su esquema. Como el gateway describe el diseño de la
memoria v1.2, las pruebas toleran solo las diferencias que la memoria recoge como ajustes pendientes
(sección 9.2) y las declaran una a una: cupo nulo en los abonos (A-04), `event_date` en las entradas
(A-15), alquileres como `Space` y resolución por `space_id` (A-06) y receptor `POST /domain-events`
(A-07 y A-10). Si se implementa uno de esos ajustes, la prueba avisa para retirar su excepción.
