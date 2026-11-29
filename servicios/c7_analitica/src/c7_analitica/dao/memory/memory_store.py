"""
Datos de prueba de C7 en memoria (modo demo). C7 no tiene datos propios: son las vistas que habrian
construido los eventos de dominio con los datos demo de los demas microservicios (los eventos, abonos y
entradas de C2 y C5, los espacios de C4, el pedido de C6, los usuarios de C1 y los artistas de C3).

DB es {coleccion: {doc_id: documento}}, con los mismos nombres y campos que Firestore.
"""
from ..colecciones import (PROCESSED_EVENTS, ROLES_DOC, SIN_EVENTO, STATS_ARTISTS, STATS_EVENT_SALES,
                           STATS_MERCH, STATS_SPACES, STATS_USERS, USER_AFFINITY)


def _abono(name, price, quota, sold):
    return {"name": name, "price": price, "quota": quota, "sold": sold, "version": 1}


def _slot(artist_id, start, end, status, version):
    return {"artist_id": artist_id, "start": start, "end": end, "status": status, "version": version}


def _evento(name, fecha, status, vendidas, ingresos, abonos, dias, slots, actualizado):
    return {"name": name, "date": fecha, "end_date": fecha, "status": status, "version": 1,
            "tickets_sold": vendidas, "tickets_cancelled": 0, "revenue": ingresos,
            "quota_total": sum(a["quota"] for a in abonos.values()), "passes": abonos,
            "sales_by_day": dias, "slots": slots, "updated_at": actualizado}


def _espacio(space_type, rentable, price, status="free", rental_price=0.0, rental_id=None, rental_version=0):
    return {"space_type": space_type, "rentable": rentable, "price": price, "status": status,
            "rental_price": rental_price, "rental_id": rental_id, "rental_version": rental_version, "version": 1}


DB = {
    STATS_EVENT_SALES: {
        "event_belgium": _evento(
            "Subsonic Belgium", "2026-07-24", "finished", 1, 299.0,
            {"pass1": _abono("Full Madness", 299.0, 500, 1), "pass2": _abono("VIP Comfort", 599.0, 500, 0)},
            {"2026-09-01": {"tickets": 1, "revenue": 299.0}},
            {"slot_0003": _slot("artist_nova", "2026-07-24T22:00:00+02:00", "2026-07-24T23:30:00+02:00",
                                "confirmed", 2)},
            "2026-09-01T18:30:00+00:00"),
        "event_brasil": _evento(
            "Subsonic Brasil", "2027-04-30", "published", 1, 120.0,
            {"pass3": _abono("Day Pass", 120.0, 500, 1)},
            {"2026-09-10": {"tickets": 1, "revenue": 120.0}},
            {"slot_0001": _slot("artist_lumen", "2027-04-30T20:00:00+02:00", "2027-04-30T21:30:00+02:00",
                                "confirmed", 2),
             "slot_0002": _slot("artist_echo", "2027-04-30T22:00:00+02:00", "2027-04-30T23:30:00+02:00",
                                "scheduled", 1)},
            "2026-09-10T12:05:00+00:00"),
        "event_madrid": _evento("Subsonic Madrid", "2027-06-12", "draft", 0, 0.0, {}, {}, {},
                                "2026-10-01T09:00:00+00:00"),
    },
    STATS_SPACES: {
        "event_belgium": {"spaces": {"space1": _espacio("food truck", True, 800.0),
                                     "space2": _espacio("merchandising", True, 1200.0)}},
        "event_brasil": {"spaces": {"space3": _espacio("bebida", True, 950.0, "requested", 0.0, "rental_demo1", 1),
                                    "space4": _espacio("food truck", True, 700.0),
                                    "space5": _espacio("merchandising", True, 1000.0),
                                    "stage_brasil_main": _espacio("escenario", False, 0.0)}},
        "event_madrid": {"spaces": {"stage_madrid_main": _espacio("escenario", False, 0.0)}},
    },
    STATS_MERCH: {
        "merch1": {"name": None, "orders": 1, "units": 2, "revenue": 50.0, "stock_out": False,
                   "stock_version": 0, "updated_at": "2026-09-10T12:05:00+00:00"},
    },
    STATS_USERS: {ROLES_DOC: {"by_role": {"client": 1, "provider": 3, "admin": 1}}},
    STATS_ARTISTS: {
        "artist_nova": {"musicgenre": "techno", "status": "active", "version": 1},
        "artist_lumen": {"musicgenre": "house", "status": "active", "version": 1},
        "artist_echo": {"musicgenre": "trance", "status": "active", "version": 1},
        "artist_vortex": {"musicgenre": "dnb", "status": "active", "version": 1},
        "artist_mirage": {"musicgenre": "progressive", "status": "active", "version": 1},
        "artist_solace": {"musicgenre": "ambient", "status": "active", "version": 1},
    },
    # Solo los usuarios con consentimiento. Aqui nadie lo ha dado todavia: recomendaciones genericas.
    USER_AFFINITY: {},
    PROCESSED_EVENTS: {},
}
