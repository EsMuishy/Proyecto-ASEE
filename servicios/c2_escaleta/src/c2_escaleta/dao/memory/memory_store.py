"""
Datos de prueba de C2 en memoria (modo demo). Los eventos de PI (subsonic/model/dao/memory/memory_store.py)
con los campos de c2-escaleta.yaml y el estado que les dio migrar_firebase.py (event_belgium ya paso:
finished; end_date = date), mas un evento en borrador (el mismo que tienen C4 y C5 en su replica) y
tres actuaciones de ejemplo.

Cada evento y cada slot guardan ademas su version (ADR-17). Las fechas se guardan como texto, igual
que en Firestore.
"""

EVENTS = {
    "event_belgium": {"name": "Subsonic Belgium", "date": "2026-07-24", "end_date": "2026-07-24",
                      "image": "https://picsum.photos/seed/belgium/800/500",
                      "description": "La edición principal en Boom, Bélgica.", "location": "Boom, Bélgica",
                      "price": 0, "artists": ["artist_nova", "artist_lumen", "artist_echo"],
                      "services": ["Food trucks", "Merchandising", "Zona VIP"],
                      "status": "finished", "version": 1},
    "event_brasil": {"name": "Subsonic Brasil", "date": "2027-04-30", "end_date": "2027-04-30",
                     "image": "https://picsum.photos/seed/brasil/800/500",
                     "description": "Subsonic cruza el Atlántico hasta São Paulo.",
                     "location": "Itu, São Paulo, Brasil", "price": 0, "artists": ["artist_lumen", "artist_echo"],
                     "services": ["Food trucks", "Camping"], "status": "published", "version": 1},
    "event_madrid": {"name": "Subsonic Madrid", "date": "2027-06-12", "end_date": "2027-06-13",
                     "image": "https://picsum.photos/seed/madrid/800/500",
                     "description": "Edición en borrador en IFEMA.", "location": "IFEMA, Madrid",
                     "price": 0, "artists": [], "services": ["Food trucks"], "status": "draft", "version": 1},
}

SLOTS = {
    "slot_0001": {"event_id": "event_brasil", "stage_id": "stage_brasil_main", "artist_id": "artist_lumen",
                  "artist_name": "Lumen", "start": "2027-04-30T20:00:00+02:00", "end": "2027-04-30T21:30:00+02:00",
                  "status": "confirmed", "version": 2},
    "slot_0002": {"event_id": "event_brasil", "stage_id": "stage_brasil_main", "artist_id": "artist_echo",
                  "artist_name": "Echo Drift", "start": "2027-04-30T22:00:00+02:00",
                  "end": "2027-04-30T23:30:00+02:00", "status": "scheduled", "version": 1},
    "slot_0003": {"event_id": "event_belgium", "stage_id": "stage_belgium_main", "artist_id": "artist_nova",
                  "artist_name": "Nova Pulse", "start": "2026-07-24T22:00:00+02:00",
                  "end": "2026-07-24T23:30:00+02:00", "status": "confirmed", "version": 2},
}

# outbox_c2: eventos pendientes de publicar (ADR-13).
OUTBOX = []
