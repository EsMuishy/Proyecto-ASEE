"""Pruebas de los DAO de Firebase de C4 con el Firestore falso (sin red ni clave de servicio)."""
import copy

import pytest

from c4_espacios.dao.factory import set_factory
from c4_espacios.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c4_espacios.impl.comun import crear_token
from firestore_falso import ConectorFalso

ADMIN = {"Authorization": f"Bearer {crear_token('u_admin', 'admin')}"}
PROV = {"Authorization": f"Bearer {crear_token('prov_a', 'provider')}"}
PROV2 = {"Authorization": f"Bearer {crear_token('prov_b', 'provider')}"}
C2 = {"Authorization": f"Bearer {crear_token('c2', 'service')}"}
PUBLICADOR = {"Authorization": f"Bearer {crear_token('publicador', 'publicador')}"}


@pytest.fixture
def db():
    conector = ConectorFalso()
    # Datos tal y como quedaron tras migrar_firebase.py
    for event_id, status in (("event_belgium", "finished"), ("event_brasil", "published")):
        conector.coleccion("event_refs_c4").document(event_id).set({
            "event_id": event_id, "name": event_id.replace("event_", "Subsonic ").title(), "date": "2027-04-30",
            "end_date": "2027-04-30", "location": "X", "status": status, "version": 1})
    conector.coleccion("spaces").document("pi_libre").set({
        "space_type": "food truck", "event_id": "event_brasil", "event_name": "Subsonic Brasil",
        "location": "Zona Norte", "dimensions": "6x3 m", "size": 18, "price": 800, "status": "free",
        "included_services": ["Agua"], "rented_by": "", "capacity": None, "version": 1})
    conector.coleccion("spaces").document("pi_sin_migrar").set({
        "space_type": "Bebida", "event_id": "event_brasil", "event_name": "", "location": "Centro",
        "size": "", "price": 950.0, "status": "free"})
    set_factory(FirebaseDAOFactory(conector))
    yield conector.db.datos
    set_factory(None)


def outbox(datos):
    return sorted((v for k, v in datos.items() if k.startswith("outbox_c4/")), key=lambda e: e["type"])


def test_lee_espacios_de_pi(client, db):
    s = client.get("/api/v1/spaces/pi_sin_migrar").json()
    assert s["space_type"] == "bebida" and s["size"] is None and s["event_name"] is None and s["rented_by"] is None
    assert [x["space_id"] for x in client.get("/api/v1/spaces").json()] == ["pi_libre", "pi_sin_migrar"]


def test_solicitud_y_aprobacion_en_transacciones(client, db):
    rental = client.post("/api/v1/spaces/pi_libre/rentals", json={"comment": "Hola"}, headers=PROV).json()
    ruta = f"rentals/{rental['rental_id']}"
    assert db[ruta]["status"] == "pending" and db[ruta]["version"] == 1
    assert db["spaces/pi_libre"]["status"] == "requested" and db["spaces/pi_libre"]["rented_by"] == "prov_a"
    assert db["spaces/pi_libre"]["version"] == 2
    assert client.post("/api/v1/spaces/pi_libre/rentals", headers=PROV2).status_code == 409
    r = client.post(f"/api/v1/rentals/{rental['rental_id']}/resolution", json={"approve": True}, headers=ADMIN)
    assert r.status_code == 200
    assert db[ruta]["status"] == "approved" and db[ruta]["resolved_by"] == "u_admin" and db[ruta]["version"] == 2
    assert db["spaces/pi_libre"]["status"] == "rented"
    assert [e["type"] for e in outbox(db)] == ["AlquilerSolicitado", "EspacioAlquilado"]


def test_rechazo_deja_rented_by_vacio(client, db):
    rental = client.post("/api/v1/spaces/pi_libre/rentals", headers=PROV).json()
    client.post(f"/api/v1/rentals/{rental['rental_id']}/resolution", json={"approve": False}, headers=ADMIN)
    assert db["spaces/pi_libre"]["status"] == "free" and db["spaces/pi_libre"]["rented_by"] == ""


def test_si_falla_una_regla_no_se_escribe_nada(client, db):
    antes = copy.deepcopy(db)
    r = client.post("/api/v1/spaces", json={"event_id": "event_belgium", "space_type": "vip", "location": "A",
                                            "price": 1.0}, headers=ADMIN)
    assert r.status_code == 409                                       # evento finished
    assert client.post("/api/v1/spaces/pi_sin_migrar/rentals", headers=PROV).status_code == 201
    antes = copy.deepcopy(db)
    assert client.post("/api/v1/spaces/pi_sin_migrar/rentals", headers=PROV2).status_code == 409
    assert db == antes


def test_crear_y_modificar_con_ev18(client, db):
    s = client.post("/api/v1/spaces", json={"event_id": "event_brasil", "space_type": "escenario",
                                            "location": "Explanada", "price": 0}, headers=ADMIN).json()
    assert db[f"spaces/{s['space_id']}"]["version"] == 1 and db[f"spaces/{s['space_id']}"]["rented_by"] == ""
    client.patch(f"/api/v1/spaces/{s['space_id']}", json={"capacity": 5000}, headers=ADMIN)
    assert db[f"spaces/{s['space_id']}"]["version"] == 2
    evs = [e for e in outbox(db) if e["type"] == "EspacioActualizado"]
    assert sorted(e["aggregate_version"] for e in evs) == [1, 2] and evs[0]["data"]["rentable"] is False
    assert [x["space_id"] for x in client.get("/api/v1/events/event_brasil/stages", headers=C2).json()] == [s["space_id"]]


def test_replica_en_event_refs_c4(client, db):
    evento = {"event_uuid": "u1", "type": "EventoModificado", "version": 1, "occurred_at": "2026-10-20T10:00:00Z",
              "source": "C2", "aggregate_id": "event_brasil", "aggregate_version": 2,
              "data": {"event_id": "event_brasil", "name": "Subsonic São Paulo", "date": "2027-05-01",
                       "location": "Itu", "status": "published"}}
    assert client.post("/api/v1/domain-events", json=evento, headers=PUBLICADOR).status_code == 204
    assert db["event_refs_c4/event_brasil"]["version"] == 2 and db["event_refs_c4/event_brasil"]["date"] == "2027-05-01"
    assert db["spaces/pi_libre"]["event_name"] == "Subsonic São Paulo"
    evento["aggregate_version"] = 1
    evento["data"]["name"] = "Viejo"
    client.post("/api/v1/domain-events", json=evento, headers=PUBLICADOR)
    assert db["event_refs_c4/event_brasil"]["name"] == "Subsonic São Paulo"
