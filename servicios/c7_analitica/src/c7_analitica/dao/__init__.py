"""
Acceso a datos de C7 (patrones DAO + Abstract Factory, como en Subsonic).

C7 no es propietario de datos operativos: solo guarda vistas de lectura agregadas que construye con
los eventos de dominio de los demas componentes (RN-C7-01). La logica de negocio (impl/) solo conoce
las interfaces y pide los DAO a la factoria que devuelve get_factory().

Colecciones (nombres en colecciones.py):
  stats_event_sales/{event_id}   ventas del evento, abonos, serie de ventas y copia de su escaleta
  stats_spaces/{event_id}        espacios alquilables del evento y su estado
  stats_merch/{merch_id}         pedidos, unidades e ingresos de cada producto
  stats_users/roles              numero de usuarios por rol (solo contadores)
  stats_artists/{artist_id}      genero y estado de cada artista (EV-06)
  user_affinity/{user_id}        afinidad por genero (solo usuarios con consentimiento, RN-C7-05)
  processed_events/{event_uuid}  eventos ya procesados, con caducidad de 30 dias (RN-C7-02)
"""
