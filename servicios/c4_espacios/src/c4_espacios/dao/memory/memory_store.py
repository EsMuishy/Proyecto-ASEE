"""
Datos de prueba de C4 en memoria (modo demo). Los tres espacios del modo demo de Subsonic
(subsonic/model/dao/memory/memory_store.py) con los campos de c4-espacios.yaml, dos espacios libres
de event_brasil (space4 y space5) para poder enseñar el alquiler, dos escenarios para que C2 pueda
validar actuaciones (I-05) y una solicitud pendiente de ejemplo.

La replica event_refs tiene los eventos de PI con el estado que les dio la migracion
(event_belgium ya paso: finished) y un evento en borrador para probar la RN-C4-06.
"""

EVENT_REFS = {
    "event_belgium": {"event_id": "event_belgium", "name": "Subsonic Belgium", "date": "2026-07-24",
                      "end_date": "2026-07-24", "location": "Boom, Bélgica", "status": "finished", "version": 1},
    "event_brasil": {"event_id": "event_brasil", "name": "Subsonic Brasil", "date": "2027-04-30",
                     "end_date": "2027-04-30", "location": "Itu, São Paulo, Brasil", "status": "published", "version": 1},
    "event_madrid": {"event_id": "event_madrid", "name": "Subsonic Madrid", "date": "2027-06-12",
                     "end_date": "2027-06-13", "location": "IFEMA, Madrid", "status": "draft", "version": 1},
}


def _espacio(space_id, event_id, space_type, location, dimensions, size, price, servicios,
             status="free", rented_by="", capacity=None):
    return {"space_id": space_id, "event_id": event_id, "event_name": EVENT_REFS[event_id]["name"],
            "space_type": space_type, "location": location, "dimensions": dimensions, "size": size,
            "capacity": capacity, "price": price, "included_services": servicios, "status": status,
            "rented_by": rented_by, "version": 1}


# Cada espacio guarda ademas su version (ADR-17), que no sale en la API.
SPACES = {s["space_id"]: s for s in [
    _espacio("space1", "event_belgium", "food truck", "Zona Norte", "6x3 m", 18, 800.0, ["Electricidad", "Agua"]),
    _espacio("space2", "event_belgium", "merchandising", "Entrada principal", "4x4 m", 16, 1200.0,
             ["Electricidad", "Mostrador"]),
    _espacio("space3", "event_brasil", "bebida", "Zona central", "5x5 m", 25, 950.0,
             ["Electricidad", "Agua", "Refrigeración"], status="requested", rented_by="demo_provider"),
    # Libres y de un evento publicado: los que un proveedor puede pedir en la demo.
    _espacio("space4", "event_brasil", "food truck", "Zona de camping", "6x3 m", 18, 700.0,
             ["Electricidad", "Agua"]),
    _espacio("space5", "event_brasil", "merchandising", "Acceso sur", "4x4 m", 16, 1000.0,
             ["Electricidad", "Mostrador"]),
    _espacio("stage_brasil_main", "event_brasil", "escenario", "Explanada principal", "40x20 m", 800, 0.0,
             ["Sonido", "Iluminación"], capacity=20000),
    _espacio("stage_madrid_main", "event_madrid", "escenario", "Pabellón 9", "30x15 m", 450, 0.0,
             ["Sonido", "Iluminación"], capacity=12000),
]}

# Solicitudes de alquiler. La de space3 es la que lo tiene en 'requested' (RN-C4-05).
RENTALS = {
    "rental_demo1": {"rental_id": "rental_demo1", "space_id": "space3", "provider_id": "demo_provider",
                     "status": "pending", "requested_at": "2026-10-15T09:30:00+00:00",
                     "provider_comment": "Barra de cócteles sin alcohol.", "resolved_at": None,
                     "comment": None, "resolved_by": None, "version": 1},
}

# outbox_c4: eventos pendientes de publicar (ADR-13).
OUTBOX = []
