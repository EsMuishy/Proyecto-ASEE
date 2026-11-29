"""Nombres de las colecciones de C7 (servicios/MODELO_DATOS.md) y valores fijos."""
STATS_EVENT_SALES = "stats_event_sales"
STATS_SPACES = "stats_spaces"
STATS_MERCH = "stats_merch"
STATS_USERS = "stats_users"            # un unico documento, ROLES_DOC, con los contadores por rol
STATS_ARTISTS = "stats_artists"
USER_AFFINITY = "user_affinity"
PROCESSED_EVENTS = "processed_events"

ROLES_DOC = "roles"
SIN_EVENTO = "_sin_evento"             # espacios de los que aun no se sabe a que evento pertenecen
RETENCION_DIAS = 30                    # caducidad de processed_events (TTL, memoria 6.5)
