"""
Datos de prueba de C5 en memoria (modo demo). Los abonos y entradas del modo demo de Subsonic
(subsonic/model/dao/memory/memory_store.py) con los campos de c5-entradas.yaml, cupo de 500 por
abono repartido en 20 fragmentos (ADR-18), igual que dejo la base de datos migrar_firebase.py.

La replica event_refs es la misma que la de C4: event_belgium ya paso (finished), event_brasil
esta publicado y event_madrid es un borrador.
"""
FRAGMENTOS = 20

EVENT_REFS = {
    "event_belgium": {"event_id": "event_belgium", "name": "Subsonic Belgium", "date": "2026-07-24",
                      "end_date": "2026-07-24", "location": "Boom, Bélgica", "status": "finished", "version": 1},
    "event_brasil": {"event_id": "event_brasil", "name": "Subsonic Brasil", "date": "2027-04-30",
                     "end_date": "2027-04-30", "location": "Itu, São Paulo, Brasil", "status": "published", "version": 1},
    "event_madrid": {"event_id": "event_madrid", "name": "Subsonic Madrid", "date": "2027-06-12",
                     "end_date": "2027-06-13", "location": "IFEMA, Madrid", "status": "draft", "version": 1},
}

# Cada abono guarda ademas su version (ADR-17), que no sale en la API.
PASSES = {
    "pass1": {"pass_id": "pass1", "event_id": "event_belgium", "name": "Full Madness", "price": 299.0,
              "services": ["Acceso 3 días", "Camping"], "description": "Acceso completo al festival.",
              "quota": 500, "version": 1},
    "pass2": {"pass_id": "pass2", "event_id": "event_belgium", "name": "VIP Comfort", "price": 599.0,
              "services": ["Acceso 3 días", "Zona VIP", "Barra premium"],
              "description": "La mejor experiencia con accesos exclusivos.", "quota": 500, "version": 1},
    "pass3": {"pass_id": "pass3", "event_id": "event_brasil", "name": "Day Pass", "price": 120.0,
              "services": ["Acceso 1 día"], "description": "Entrada para una jornada.", "quota": 500, "version": 1},
}

# pass_id -> {shard_id: {"quota", "sold"}}. 500 / 20 = 25 plazas por fragmento.
SHARDS = {pass_id: {str(n): {"quota": 25, "sold": 0} for n in range(FRAGMENTOS)} for pass_id in PASSES}
SHARDS["pass1"]["0"]["sold"] = 1       # ticket_demo1
SHARDS["pass3"]["0"]["sold"] = 1       # ticket_demo2

TICKETS = {
    "ticket_demo1": {"ticket_id": "ticket_demo1", "user_id": "demo_client", "event_id": "event_belgium",
                     "pass_id": "pass1", "event_name": "Subsonic Belgium", "pass_name": "Full Madness",
                     "event_date": "2026-07-24", "price": 299.0, "purchase_date": "2026-09-01T18:30:00+00:00",
                     "status": "active", "qr_code": None, "shard_id": "0", "version": 1},
    "ticket_demo2": {"ticket_id": "ticket_demo2", "user_id": "demo_client", "event_id": "event_brasil",
                     "pass_id": "pass3", "event_name": "Subsonic Brasil", "pass_name": "Day Pass",
                     "event_date": "2027-04-30", "price": 120.0, "purchase_date": "2026-09-10T12:05:00+00:00",
                     "status": "active", "qr_code": None, "shard_id": "0", "version": 1},
}

# outbox_c5: eventos pendientes de publicar (ADR-13).
OUTBOX = []
