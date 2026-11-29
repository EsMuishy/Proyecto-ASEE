"""Pruebas de los DAO de Firebase de C2 con el Firestore falso (sin red ni clave de servicio)."""
import copy

import pytest

from c2_escaleta.dao.factory import set_factory
from c2_escaleta.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c2_escaleta.impl.clientes import set_clientes
from c2_escaleta.impl.comun import crear_token
from firestore_falso import ConectorFalso

ADMIN = {"Authorization": f"Bearer {crear_token('u_admin', 'admin')}"}
C7 = {"Authorization": f"Bearer {crear_token('c7', 'service')}"}


@pytest.fixture
def db():
    conector = ConectorFalso()
    # Eventos de PI tal y como quedaron tras migrar_firebase.py (fecha como texto, "" en vez de null)
    conector.coleccion("events").document("event_brasil").set({
        "name": "Subsonic Brasil", "date": "2027-04-30", "end_date": "2027-04-30", "image": "",
        "description": "Subsonic cruza el Atlántico.", "location": "Itu, São Paulo, Brasil", "price": 0,
        "artists": ["artist_lumen", "artist_echo"], "services": ["Food trucks", "Camping"],
        "status": "published", "version": 1})
    conector.coleccion("events").document("event_belgium").set({
        "name": "Subsonic Belgium", "date": "2026-07-24", "end_date": "2026-07-24", "image": "",
        "description": "", "location": "Boom, Bélgica", "price": 0, "artists": [], "services": [],
        "status": "finished", "version": 1})
    conector.coleccion("slots").document("slot_pi").set({
        "event_id": "event_brasil", "stage_id": "stage_brasil_main", "artist_id": "artist_lumen",
        "artist_name": "Lumen", "start": "2027-04-30T20:00:00+02:00", "end": "2027-04-30T21:30:00+02:00",
        "status": "confirmed", "version": 2})
    set_factory(FirebaseDAOFactory(conector))
    set_clientes(None)
    yield conector.db.datos
    set_factory(None)
    set_clientes(None)


def outbox(datos):
    return sorted((v for k, v in datos.items() if k.startswith("outbox_c2/")), key=lambda e: e["occurred_at"])


def test_lee_eventos_de_pi(client, db):
    [e] = client.get("/api/v1/events").json()                          # visitante: solo published
    assert e["event_id"] == "event_brasil" and e["date"] == "2027-04-30" and e["image"] is None
    assert e["version"] == 1 and e["services"] == ["Food trucks", "Camping"] and e["price"] == 0
    assert [x["event_id"] for x in client.get("/api/v1/events", headers=ADMIN).json()] == ["event_belgium", "event_brasil"]
    assert client.get("/api/v1/events/event_belgium").status_code == 404
    assert client.get("/api/v1/events/event_belgium", headers=ADMIN).json()["description"] is None


def test_evento_sin_los_campos_nuevos_se_lee_con_valores_por_defecto(client, db):
    db["events/event_viejo"] = {"name": "Viejo", "date": "2025-01-01", "location": "Madrid"}      # sin status, end_date ni version
    e = client.get("/api/v1/events/event_viejo").json()
    assert e["status"] == "published" and e["end_date"] == "2025-01-01" and e["version"] == 1


def test_crear_y_publicar_evento_con_su_evento_en_el_outbox(client, db):
    e = client.post("/api/v1/events", json={"name": "Subsonic Lisboa", "date": "2027-09-10", "location": "Lisboa"},
                    headers=ADMIN).json()
    assert db[f"events/{e['event_id']}"]["status"] == "draft" and db[f"events/{e['event_id']}"]["version"] == 1
    assert db[f"events/{e['event_id']}"]["date"] == "2027-09-10" and "event_id" not in db[f"events/{e['event_id']}"]
    r = client.patch(f"/api/v1/events/{e['event_id']}", json={"status": "published", "price": 99.5}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["version"] == 2 and r.json()["price"] == 99.5
    assert db[f"events/{e['event_id']}"]["version"] == 2 and db[f"events/{e['event_id']}"]["status"] == "published"
    assert [(x["type"], x["aggregate_version"]) for x in outbox(db)] == [("EventoCreado", 1), ("EventoPublicado", 2)]
    assert client.patch(f"/api/v1/events/{e['event_id']}", json={"status": "published"}, headers=ADMIN).status_code == 409
    assert len(outbox(db)) == 2


def test_evento_finalizado_no_escribe_nada(client, db):
    antes = copy.deepcopy(db)
    assert client.patch("/api/v1/events/event_belgium", json={"name": "x"}, headers=ADMIN).status_code == 409
    assert client.patch("/api/v1/events/no_existe", json={"name": "x"}, headers=ADMIN).status_code == 404
    assert db == antes


def test_programar_actuacion_con_solapes(client, db):
    cuerpo = {"stage_id": "stage_brasil_main", "artist_id": "artist_nova",
              "start": "2027-04-30T10:00:00+02:00", "end": "2027-04-30T11:00:00+02:00"}
    # El escenario de C4 y el artista de C3 se simulan (el escenario del evento y Nova Pulse existen)
    from c2_escaleta.impl.clientes import ClientesSimulados
    clientes = ClientesSimulados()
    clientes.escenarios_c4["event_brasil"] = {"stage_brasil_main"}
    set_clientes(clientes)
    r = client.post("/api/v1/events/event_brasil/slots", json=cuerpo, headers=ADMIN)
    assert r.status_code == 201
    s = r.json()
    doc = db[f"slots/{s['slot_id']}"]
    assert doc["version"] == 1 and doc["status"] == "scheduled" and doc["artist_name"] == "Nova Pulse"
    assert "slot_id" not in doc and doc["event_id"] == "event_brasil"
    assert [x["type"] for x in outbox(db)] == ["SlotProgramado"]
    antes = copy.deepcopy(db)
    solape = {**cuerpo, "artist_id": "artist_vortex", "start": "2027-04-30T20:30:00+02:00", "end": "2027-04-30T21:00:00+02:00"}
    r = client.post("/api/v1/events/event_brasil/slots", json=solape, headers=ADMIN)       # choca con slot_pi (de PI)
    assert r.status_code == 409 and r.json()["details"]["slots"] == ["slot_pi"]
    assert db == antes                                                                     # solape: no se escribe nada


def test_modificar_actuacion_cambia_version_y_guarda_ev05(client, db):
    r = client.patch("/api/v1/slots/slot_pi", json={"status": "cancelled"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["version"] == 3
    assert db["slots/slot_pi"]["status"] == "cancelled" and db["slots/slot_pi"]["version"] == 3
    [ev] = outbox(db)
    assert ev["type"] == "SlotModificado" and ev["aggregate_id"] == "slot_pi" and ev["aggregate_version"] == 3
    assert client.patch("/api/v1/slots/slot_pi", json={"status": "confirmed"}, headers=ADMIN).status_code == 409
    r = client.get("/api/v1/slots/slot_pi")
    assert r.status_code == 200 and r.json()["start"].startswith("2027-04-30T20:00:00")


def test_cambiar_artista_en_firebase(client, db):
    r = client.patch("/api/v1/slots/slot_pi", json={"artist_id": "artist_solace"}, headers=ADMIN)
    assert r.status_code == 200 and db["slots/slot_pi"]["artist_name"] == "Solace"
    [ev] = outbox(db)
    assert ev["data"]["artist_id"] == "artist_solace" and ev["data"]["previous_artist_id"] == "artist_lumen"


def test_escaleta_y_actuaciones_de_un_artista(client, db):
    [s] = client.get("/api/v1/events/event_brasil/slots").json()
    assert s["slot_id"] == "slot_pi" and s["version"] == 2
    [dia] = client.get("/api/v1/events/event_brasil/lineup").json()["days"]
    assert dia["date"] == "2027-04-30" and dia["stages"][0]["slots"][0]["slot_id"] == "slot_pi"
    assert [x["slot_id"] for x in client.get("/api/v1/artists/artist_lumen/slots", headers=C7).json()] == ["slot_pi"]
    assert client.get("/api/v1/artists/artist_echo/slots", headers=C7).json() == []
