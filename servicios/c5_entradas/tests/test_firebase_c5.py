"""Pruebas de los DAO de Firebase de C5 con el Firestore falso (sin red ni clave de servicio)."""
import copy

import pytest

from c5_entradas.dao.factory import set_factory
from c5_entradas.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c5_entradas.impl.comun import crear_token
from firestore_falso import ConectorFalso

ADMIN = {"Authorization": f"Bearer {crear_token('u_admin', 'admin')}"}
CLIENTE = {"Authorization": f"Bearer {crear_token('uid_c', 'client')}"}
C2 = {"Authorization": f"Bearer {crear_token('c2', 'service')}"}
PUBLICADOR = {"Authorization": f"Bearer {crear_token('publicador', 'publicador')}"}


@pytest.fixture
def db():
    conector = ConectorFalso()
    # Datos tal y como quedaron tras migrar_firebase.py (cupo pequeño para probar el agotado)
    conector.coleccion("event_refs_c5").document("event_brasil").set({
        "event_id": "event_brasil", "name": "Subsonic Brasil", "date": "2027-04-30", "end_date": "2027-04-30",
        "location": "Itu", "status": "published", "version": 1})
    abono = conector.coleccion("passes").document("pass3")
    abono.set({"event_id": "event_brasil", "name": "Day Pass", "price": 120, "services": ["Acceso 1 día"],
               "description": "", "pass_id": "pass3", "quota": 3, "version": 1})
    for n in range(20):
        abono.collection("shards").document(str(n)).set({"quota": 1 if n < 3 else 0, "sold": 1 if n == 0 else 0})
    conector.coleccion("tickets").document("pi_ticket").set({
        "user_id": "uid_c", "event_id": "event_brasil", "pass_id": "pass3", "event_name": "Subsonic Brasil",
        "pass_name": "Day Pass", "price": 120.0, "purchase_date": "2026-09-10 12:05:00", "status": "active",
        "ticket_id": "pi_ticket", "event_date": "2027-04-30", "shard_id": "0", "version": 1})
    set_factory(FirebaseDAOFactory(conector))
    yield conector.db.datos
    set_factory(None)


def outbox(datos):
    return [v for k, v in datos.items() if k.startswith("outbox_c5/")]


def test_lee_abonos_y_entradas_de_pi(client, db):
    p = client.get("/api/v1/passes/pass3").json()
    assert p["quota"] == 3 and p["available"] == 2 and p["price"] == 120.0 and p["description"] is None
    [t] = client.get("/api/v1/tickets/me", headers=CLIENTE).json()
    assert t["purchase_date"].startswith("2026-09-10T12:05:00") and t["qr_code"] is None


def test_compra_en_un_fragmento_hasta_agotar(client, db):
    a = client.post("/api/v1/tickets", json={"pass_id": "pass3"}, headers=CLIENTE).json()
    b = client.post("/api/v1/tickets", json={"pass_id": "pass3"}, headers=CLIENTE).json()
    assert {a["shard_id"], b["shard_id"]} == {"1", "2"}
    assert db["passes/pass3/shards/1"]["sold"] == 1 and db["passes/pass3/shards/2"]["sold"] == 1
    assert db[f"tickets/{a['ticket_id']}"]["version"] == 1 and db[f"tickets/{a['ticket_id']}"]["qr_code"]
    antes = copy.deepcopy(db)
    assert client.post("/api/v1/tickets", json={"pass_id": "pass3"}, headers=CLIENTE).status_code == 409
    assert db == antes                                     # agotado: no se escribe nada
    assert [e["type"] for e in outbox(db)] == ["EntradaVendida", "EntradaVendida"]


def test_cancelacion_aprobada_devuelve_la_plaza_a_su_fragmento(client, db):
    client.post("/api/v1/tickets/pi_ticket/cancellation", json={"reason": "Viaje"}, headers=CLIENTE)
    assert db["tickets/pi_ticket"]["status"] == "cancellation_requested" and db["tickets/pi_ticket"]["version"] == 2
    assert db["tickets/pi_ticket"]["cancellation_reason"] == "Viaje"
    r = client.post("/api/v1/tickets/pi_ticket/cancellation/resolution", json={"approve": True}, headers=ADMIN)
    assert r.status_code == 200
    assert db["tickets/pi_ticket"]["status"] == "cancelled" and db["passes/pass3/shards/0"]["sold"] == 0
    assert sorted(e["type"] for e in outbox(db)) == ["CancelacionSolicitada", "EntradaCancelada"]


def test_crear_y_cambiar_cupo(client, db):
    p = client.post("/api/v1/passes", json={"event_id": "event_brasil", "name": "VIP", "price": 300.0, "quota": 45},
                    headers=ADMIN).json()
    pid = p["pass_id"]
    assert db[f"passes/{pid}"]["version"] == 1 and "available" not in db[f"passes/{pid}"]
    assert sum(db[f"passes/{pid}/shards/{n}"]["quota"] for n in range(20)) == 45
    r = client.patch("/api/v1/passes/pass3", json={"quota": 40}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["available"] == 39
    assert sum(db[f"passes/pass3/shards/{n}"]["quota"] for n in range(20)) == 40
    assert db["passes/pass3/shards/0"]["quota"] >= 1                     # no baja de su sold
    assert db["passes/pass3"]["quota"] == 40 and db["passes/pass3"]["version"] == 2
    assert client.patch("/api/v1/passes/pass3", json={"quota": 0}, headers=ADMIN).status_code == 400


def test_replica_en_event_refs_c5(client, db):
    evento = {"event_uuid": "u1", "type": "EventoCreado", "version": 1, "occurred_at": "2026-10-20T10:00:00Z",
              "source": "C2", "aggregate_id": "event_nuevo", "aggregate_version": 1,
              "data": {"event_id": "event_nuevo", "name": "Nuevo", "date": "2027-10-01", "status": "draft"}}
    assert client.post("/api/v1/domain-events", json=evento, headers=PUBLICADOR).status_code == 204
    assert db["event_refs_c5/event_nuevo"]["status"] == "draft" and db["event_refs_c5/event_nuevo"]["end_date"] == "2027-10-01"
