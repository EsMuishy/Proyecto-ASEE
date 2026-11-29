"""Pruebas de la logica de negocio de C2 con los datos de prueba en memoria."""
import asyncio
import copy
from datetime import date

import pytest

from c2_escaleta.dao.factory import get_factory
from c2_escaleta.dao.memory import memory_store as store
from c2_escaleta.impl.clientes import ClientesSimulados, set_clientes
from c2_escaleta.impl.comun import Contexto, _contexto, crear_token
from c2_escaleta.impl.finalizacion import finalizar_eventos_vencidos
from c2_escaleta.impl.interno import Interno


def como(user_id, role):
    return {"Authorization": f"Bearer {crear_token(user_id, role)}"}


ADMIN = como("u_admin", "admin")
CLIENTE = como("demo_client", "client")
PROV = como("u_prov", "provider")
C7 = como("c7", "service")


@pytest.fixture(autouse=True)
def datos_limpios():
    """Cada prueba parte de los datos de prueba originales y de unos clientes C3/C4 simulados nuevos."""
    copia = (copy.deepcopy(store.EVENTS), copy.deepcopy(store.SLOTS), copy.deepcopy(store.OUTBOX))
    set_clientes(None)
    yield
    store.EVENTS, store.SLOTS, store.OUTBOX = copia
    set_clientes(None)


def outbox():
    return get_factory().getOutboxDAO().get_events()


def nuevo_evento(client, **extra):
    r = client.post("/api/v1/events", json={"name": "Subsonic Lisboa", "date": "2027-09-10", "end_date": "2027-09-11",
                                            "location": "Lisboa, Portugal", **extra}, headers=ADMIN)
    assert r.status_code == 201, r.json()
    return r.json()


def cuerpo_slot(stage="stage_brasil_main", artist="artist_nova", inicio="2027-04-30T10:00:00+02:00",
                fin="2027-04-30T11:00:00+02:00"):
    return {"stage_id": stage, "artist_id": artist, "start": inicio, "end": fin}


# ------------------------------------------------------------------ Eventos: lectura y visibilidad (RN-C2-05)

def test_listar_eventos_visitante_cliente_y_admin(client):
    r = client.get("/api/v1/events")
    assert r.status_code == 200 and [e["event_id"] for e in r.json()] == ["event_brasil"]    # solo published
    assert [e["event_id"] for e in client.get("/api/v1/events?status=draft", headers=CLIENTE).json()] == ["event_brasil"]
    assert len(client.get("/api/v1/events", headers=ADMIN).json()) == 3
    assert [e["event_id"] for e in client.get("/api/v1/events?status=draft", headers=ADMIN).json()] == ["event_madrid"]
    assert client.get("/api/v1/events", headers={"Authorization": "Bearer basura"}).status_code == 401


def test_listar_eventos_filtros_orden_y_paginacion(client):
    r = client.get("/api/v1/events", headers=ADMIN).json()
    assert [e["event_id"] for e in r] == ["event_belgium", "event_brasil", "event_madrid"]    # por fecha
    assert [e["event_id"] for e in client.get("/api/v1/events?name=MADRID", headers=ADMIN).json()] == ["event_madrid"]
    assert [e["event_id"] for e in client.get("/api/v1/events?date_from=2027-01-01&date_to=2027-05-01",
                                              headers=ADMIN).json()] == ["event_brasil"]
    assert [e["event_id"] for e in client.get("/api/v1/events?limit=1&offset=1", headers=ADMIN).json()] == ["event_brasil"]
    assert client.get("/api/v1/events?limit=0").status_code == 400


def test_detalle_de_evento(client):
    r = client.get("/api/v1/events/event_brasil")
    assert r.status_code == 200 and r.json()["date"] == "2027-04-30" and r.json()["status"] == "published"
    assert r.json()["version"] == 1
    assert client.get("/api/v1/events/event_madrid").status_code == 404                    # borrador
    assert client.get("/api/v1/events/event_madrid", headers=CLIENTE).status_code == 404
    assert client.get("/api/v1/events/event_madrid", headers=ADMIN).status_code == 200
    assert client.get("/api/v1/events/no_existe", headers=ADMIN).status_code == 404


# ------------------------------------------------------------------ Eventos: crear y modificar

def test_crear_evento(client):
    cuerpo = {"name": "Subsonic Lisboa", "date": "2027-09-10", "location": "Lisboa, Portugal"}
    assert client.post("/api/v1/events", json=cuerpo).status_code == 401
    assert client.post("/api/v1/events", json=cuerpo, headers=CLIENTE).status_code == 403
    assert client.post("/api/v1/events", json={"name": "x"}, headers=ADMIN).status_code == 400
    assert client.post("/api/v1/events", json={**cuerpo, "end_date": "2027-09-01"}, headers=ADMIN).status_code == 400
    assert client.post("/api/v1/events", json={**cuerpo, "name": "   "}, headers=ADMIN).status_code == 400
    assert outbox() == []
    r = client.post("/api/v1/events", json=cuerpo, headers=ADMIN)
    assert r.status_code == 201
    e = r.json()
    assert e["status"] == "draft" and e["version"] == 1 and e["end_date"] == "2027-09-10"   # end_date = date
    assert e["event_id"].startswith("event_subsonic_lisboa_")
    [ev] = outbox()                                                                          # EV-17 en el outbox
    assert ev["type"] == "EventoCreado" and ev["source"] == "C2" and ev["aggregate_id"] == e["event_id"]
    assert ev["aggregate_version"] == 1
    assert ev["data"] == {"event_id": e["event_id"], "name": "Subsonic Lisboa", "date": "2027-09-10",
                          "end_date": "2027-09-10", "status": "draft"}
    assert client.get(f"/api/v1/events/{e['event_id']}").status_code == 404                  # borrador: invisible


def test_publicar_evento_publica_ev03(client):
    e = nuevo_evento(client)
    url = f"/api/v1/events/{e['event_id']}"
    assert client.patch(url, json={"status": "published"}).status_code == 401
    assert client.patch(url, json={"status": "published"}, headers=CLIENTE).status_code == 403
    r = client.patch(url, json={"status": "published"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["status"] == "published" and r.json()["version"] == 2
    ev = outbox()[-1]
    assert ev["type"] == "EventoPublicado" and ev["aggregate_version"] == 2
    assert ev["data"]["status"] == "published" and ev["data"]["location"] == "Lisboa, Portugal"
    assert client.get(url).status_code == 200                                                # ya es visible
    r = client.patch(url, json={"status": "published"}, headers=ADMIN)                       # RN-C2-07
    assert r.status_code == 409 and r.json()["code"] == "CONFLICT"
    assert len(outbox()) == 2


def test_modificar_evento_publica_ev15_tambien_en_borrador(client):
    e = nuevo_evento(client)
    url = f"/api/v1/events/{e['event_id']}"
    r = client.patch(url, json={"name": "Subsonic Oporto", "date": "2027-09-12", "end_date": "2027-09-13"},
                     headers=ADMIN)
    assert r.status_code == 200 and r.json()["name"] == "Subsonic Oporto" and r.json()["version"] == 2
    ev = outbox()[-1]
    assert ev["type"] == "EventoModificado" and ev["data"]["status"] == "draft"
    assert ev["data"]["name"] == "Subsonic Oporto" and ev["data"]["date"] == "2027-09-12"
    assert client.patch(url, json={}, headers=ADMIN).status_code == 400
    assert client.patch(url, json={"status": "finished"}, headers=ADMIN).status_code == 400   # solo draft -> published
    assert client.patch(url, json={"end_date": "2027-09-01"}, headers=ADMIN).status_code == 400
    assert client.patch(url, json={"name": " "}, headers=ADMIN).status_code == 400
    assert client.patch("/api/v1/events/no_existe", json={"name": "x"}, headers=ADMIN).status_code == 404
    assert len(outbox()) == 2


def test_evento_finalizado_es_de_solo_lectura(client):
    r = client.patch("/api/v1/events/event_belgium", json={"name": "Otro"}, headers=ADMIN)
    assert r.status_code == 409 and "finalizado" in r.json()["error"]
    assert outbox() == [] and store.EVENTS["event_belgium"]["version"] == 1


def test_tarea_diaria_finaliza_eventos_vencidos(client):
    assert finalizar_eventos_vencidos(date(2027, 4, 30)) == []                               # el ultimo dia sigue abierto
    assert finalizar_eventos_vencidos(date(2027, 5, 1)) == ["event_brasil"]
    ev = outbox()[-1]
    assert ev["type"] == "EventoModificado" and ev["data"]["status"] == "finished" and ev["aggregate_version"] == 2
    assert client.get("/api/v1/events/event_brasil", headers=ADMIN).json()["status"] == "finished"
    assert client.get("/api/v1/events/event_brasil").status_code == 404                      # YAML: solo published
    assert finalizar_eventos_vencidos(date(2030, 1, 1)) == []                                # sin vuelta atras ni repeticion
    assert client.patch("/api/v1/events/event_brasil", json={"name": "x"}, headers=ADMIN).status_code == 409


# ------------------------------------------------------------------ Actuaciones: lectura

def test_listar_actuaciones_del_evento(client):
    r = client.get("/api/v1/events/event_brasil/slots")
    assert r.status_code == 200 and [s["slot_id"] for s in r.json()] == ["slot_0001", "slot_0002"]
    assert r.json()[0]["artist_name"] == "Lumen" and r.json()[0]["status"] == "confirmed" and r.json()[0]["version"] == 2
    assert [s["slot_id"] for s in client.get("/api/v1/events/event_brasil/slots?artist_id=artist_echo").json()] == ["slot_0002"]
    assert client.get("/api/v1/events/event_brasil/slots?stage_id=otro").json() == []
    assert len(client.get("/api/v1/events/event_brasil/slots?day=2027-04-30").json()) == 2
    assert client.get("/api/v1/events/event_brasil/slots?day=2027-05-01").json() == []
    assert client.get("/api/v1/events/event_brasil/slots?day=basura").status_code == 400
    assert len(client.get("/api/v1/events/event_belgium/slots").json()) == 1                  # finished: visible
    assert client.get("/api/v1/events/no_existe/slots").status_code == 404


def test_actuaciones_de_un_borrador_solo_las_ve_el_admin(client):
    assert client.post("/api/v1/events/event_madrid/slots", json=cuerpo_slot("stage_madrid_main", inicio="2027-06-12T20:00:00+02:00",
                                                                             fin="2027-06-12T21:00:00+02:00"),
                       headers=ADMIN).status_code == 201
    for url in ("/api/v1/events/event_madrid/slots", "/api/v1/events/event_madrid/lineup"):
        assert client.get(url).status_code == 404
        assert client.get(url, headers=CLIENTE).status_code == 404
        assert client.get(url, headers=ADMIN).status_code == 200
    slot_id = client.get("/api/v1/events/event_madrid/slots", headers=ADMIN).json()[0]["slot_id"]
    assert client.get(f"/api/v1/slots/{slot_id}").status_code == 404
    assert client.get(f"/api/v1/slots/{slot_id}", headers=ADMIN).status_code == 200


def test_detalle_de_actuacion(client):
    r = client.get("/api/v1/slots/slot_0001")
    assert r.status_code == 200 and r.json()["stage_id"] == "stage_brasil_main"
    assert r.json()["start"].startswith("2027-04-30T20:00:00")
    assert client.get("/api/v1/slots/no_existe").status_code == 404
    assert client.get("/api/v1/slots/slot_0001", headers={"Authorization": "Bearer basura"}).status_code == 401


def test_escaleta_agrupada_por_dia_y_escenario(client):
    r = client.post("/api/v1/events/event_brasil/slots", json=cuerpo_slot(inicio="2027-04-30T10:00:00+02:00",
                                                                          fin="2027-04-30T11:00:00+02:00"), headers=ADMIN)
    assert r.status_code == 201
    r = client.get("/api/v1/events/event_brasil/lineup")
    assert r.status_code == 200 and r.json()["event_id"] == "event_brasil"
    [dia] = r.json()["days"]
    assert dia["date"] == "2027-04-30"
    [escenario] = dia["stages"]
    assert escenario["stage_id"] == "stage_brasil_main"
    assert [s["artist_id"] for s in escenario["slots"]] == ["artist_nova", "artist_lumen", "artist_echo"]    # por hora
    assert client.get("/api/v1/events/no_existe/lineup").status_code == 404
    assert client.get("/api/v1/events/event_belgium/lineup").json()["days"][0]["date"] == "2026-07-24"


# ------------------------------------------------------------------ Actuaciones: programar

def test_programar_actuacion(client):
    url = "/api/v1/events/event_brasil/slots"
    assert client.post(url, json=cuerpo_slot()).status_code == 401
    assert client.post(url, json=cuerpo_slot(), headers=CLIENTE).status_code == 403
    assert client.post(url, json={"stage_id": "x"}, headers=ADMIN).status_code == 400
    antes = len(outbox())
    r = client.post(url, json=cuerpo_slot(), headers=ADMIN)
    assert r.status_code == 201
    s = r.json()
    assert s["status"] == "scheduled" and s["version"] == 1 and s["artist_name"] == "Nova Pulse"
    assert s["event_id"] == "event_brasil" and s["slot_id"].startswith("slot_")
    [ev] = outbox()[antes:]                                                                  # EV-04 con la actuacion completa
    assert ev["type"] == "SlotProgramado" and ev["aggregate_id"] == s["slot_id"] and ev["aggregate_version"] == 1
    assert ev["data"] == {"slot_id": s["slot_id"], "event_id": "event_brasil", "artist_id": "artist_nova",
                          "stage_id": "stage_brasil_main", "start": "2027-04-30T10:00:00+02:00",
                          "end": "2027-04-30T11:00:00+02:00", "status": "scheduled"}
    assert client.get(f"/api/v1/slots/{s['slot_id']}").json()["artist_name"] == "Nova Pulse"
    assert client.post("/api/v1/events/no_existe/slots", json=cuerpo_slot(), headers=ADMIN).status_code == 404


def test_programar_valida_fechas(client):
    url = "/api/v1/events/event_brasil/slots"
    # fin no posterior al inicio
    assert client.post(url, json=cuerpo_slot(fin="2027-04-30T10:00:00+02:00"), headers=ADMIN).status_code == 400
    # fuera de las fechas del evento (30-04-2027)
    r = client.post(url, json=cuerpo_slot(inicio="2027-04-29T22:00:00+02:00", fin="2027-04-29T23:00:00+02:00"), headers=ADMIN)
    assert r.status_code == 400 and "fechas del evento" in r.json()["error"]
    assert client.post(url, json=cuerpo_slot(inicio="2027-05-01T10:00:00+02:00", fin="2027-05-01T11:00:00+02:00"),
                       headers=ADMIN).status_code == 400
    # justo hasta la medianoche del ultimo dia
    assert client.post(url, json=cuerpo_slot(inicio="2027-04-30T23:30:00+02:00", fin="2027-05-01T00:00:00+02:00"),
                       headers=ADMIN).status_code == 201
    assert len(outbox()) == 1


def test_programar_valida_escenario_y_artista(client):
    url = "/api/v1/events/event_brasil/slots"
    r = client.post(url, json=cuerpo_slot(stage="stage_madrid_main"), headers=ADMIN)         # escenario de otro evento
    assert r.status_code == 409 and "escenario" in r.json()["error"]
    r = client.post(url, json=cuerpo_slot(artist="artist_no_existe"), headers=ADMIN)
    assert r.status_code == 409 and "artista" in r.json()["error"]
    clientes = ClientesSimulados()
    clientes.artistas_c3["artist_nova"] = ("Nova Pulse", False)                              # archivado
    set_clientes(clientes)
    assert client.post(url, json=cuerpo_slot(), headers=ADMIN).status_code == 409
    assert outbox() == []


def test_programar_en_evento_finalizado_es_409(client):
    r = client.post("/api/v1/events/event_belgium/slots", json=cuerpo_slot("stage_belgium_main", inicio="2026-07-24T10:00:00+02:00",
                                                                           fin="2026-07-24T11:00:00+02:00"), headers=ADMIN)
    assert r.status_code == 409 and "finalizado" in r.json()["error"]


def test_solapes_de_escenario_y_de_artista(client):
    url = "/api/v1/events/event_brasil/slots"
    # slot_0001: Lumen 20:00-21:30 en stage_brasil_main
    r = client.post(url, json=cuerpo_slot(artist="artist_vortex", inicio="2027-04-30T21:00:00+02:00",
                                          fin="2027-04-30T22:30:00+02:00"), headers=ADMIN)    # RN-C2-01: mismo escenario
    assert r.status_code == 409 and "Solape" in r.json()["error"] and "slot_0001" in r.json()["details"]["slots"]
    # RN-C2-02: el mismo artista en otro escenario a la vez (escenario nuevo en C4)
    clientes = ClientesSimulados()
    clientes.escenarios_c4["event_brasil"].add("stage_brasil_2")
    set_clientes(clientes)
    r = client.post(url, json=cuerpo_slot(stage="stage_brasil_2", artist="artist_lumen", inicio="2027-04-30T21:00:00+02:00",
                                          fin="2027-04-30T22:00:00+02:00"), headers=ADMIN)
    assert r.status_code == 409
    # empezar justo cuando acaba otra no es solape
    assert client.post(url, json=cuerpo_slot(artist="artist_vortex", inicio="2027-04-30T21:30:00+02:00",
                                             fin="2027-04-30T22:00:00+02:00"), headers=ADMIN).status_code == 201
    # mismo instante en otra zona horaria: 20:00+02:00 == 18:00Z
    r = client.post(url, json=cuerpo_slot(artist="artist_mirage", inicio="2027-04-30T18:30:00Z", fin="2027-04-30T19:00:00Z"),
                    headers=ADMIN)
    assert r.status_code == 409
    assert len(outbox()) == 1


def test_c3_o_c4_caidos_devuelven_503_sin_guardar_nada(client):
    url = "/api/v1/events/event_brasil/slots"
    for atributo in ("c4_disponible", "c3_disponible"):
        clientes = ClientesSimulados()
        setattr(clientes, atributo, False)
        set_clientes(clientes)
        r = client.post(url, json=cuerpo_slot(), headers=ADMIN)
        assert r.status_code == 503 and r.json()["code"] == "SERVICE_UNAVAILABLE"
        antes = copy.deepcopy(store.SLOTS)
        r = client.patch("/api/v1/slots/slot_0002", json={"artist_id": "artist_nova"} if atributo == "c3_disponible"
                         else {"stage_id": "stage_nuevo"}, headers=ADMIN)
        assert r.status_code == 503 and store.SLOTS == antes
    assert outbox() == [] and len(store.SLOTS) == 3


# ------------------------------------------------------------------ Actuaciones: modificar

def test_confirmar_y_cancelar_actuacion(client):
    url = "/api/v1/slots/slot_0002"
    assert client.patch(url, json={"status": "confirmed"}).status_code == 401
    assert client.patch(url, json={"status": "confirmed"}, headers=CLIENTE).status_code == 403
    assert client.patch(url, json={}, headers=ADMIN).status_code == 400
    assert client.patch(url, json={"status": "basura"}, headers=ADMIN).status_code == 400
    r = client.patch(url, json={"status": "confirmed"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["status"] == "confirmed" and r.json()["version"] == 2
    ev = outbox()[-1]
    assert ev["type"] == "SlotModificado" and ev["aggregate_version"] == 2 and ev["data"]["status"] == "confirmed"
    assert "previous_artist_id" not in ev["data"]
    assert client.patch(url, json={"status": "scheduled"}, headers=ADMIN).status_code == 409    # no se vuelve atras
    r = client.patch(url, json={"status": "cancelled"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["status"] == "cancelled" and r.json()["version"] == 3
    r = client.patch(url, json={"status": "confirmed"}, headers=ADMIN)                           # cancelled es final
    assert r.status_code == 409 and "cancelada" in r.json()["error"]
    assert client.patch(url, json={"start": "2027-04-30T22:00:00+02:00"}, headers=ADMIN).status_code == 409
    assert client.patch("/api/v1/slots/no_existe", json={"status": "confirmed"}, headers=ADMIN).status_code == 404
    assert len(outbox()) == 2 and client.get(url).json()["version"] == 3


def test_cancelar_libera_escenario_y_artista(client):
    url = "/api/v1/events/event_brasil/slots"
    cuerpo = cuerpo_slot(artist="artist_vortex", inicio="2027-04-30T20:30:00+02:00", fin="2027-04-30T21:00:00+02:00")
    assert client.post(url, json=cuerpo, headers=ADMIN).status_code == 409                      # choca con slot_0001
    assert client.patch("/api/v1/slots/slot_0001", json={"status": "cancelled"}, headers=ADMIN).status_code == 200
    assert client.post(url, json=cuerpo, headers=ADMIN).status_code == 201                      # ahora esta libre


def test_cambiar_artista_publica_previous_artist_id(client):
    r = client.patch("/api/v1/slots/slot_0002", json={"artist_id": "artist_solace"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["artist_id"] == "artist_solace" and r.json()["artist_name"] == "Solace"
    ev = outbox()[-1]
    assert ev["type"] == "SlotModificado" and ev["data"]["artist_id"] == "artist_solace"
    assert ev["data"]["previous_artist_id"] == "artist_echo" and ev["data"]["status"] == "scheduled"
    assert client.patch("/api/v1/slots/slot_0002", json={"artist_id": "artist_no_existe"}, headers=ADMIN).status_code == 409
    # el mismo artista de siempre no vuelve a consultarse ni genera previous_artist_id
    clientes = ClientesSimulados()
    clientes.c3_disponible = False
    set_clientes(clientes)
    r = client.patch("/api/v1/slots/slot_0001", json={"artist_id": "artist_lumen", "status": "confirmed"}, headers=ADMIN)
    assert r.status_code == 200 and "previous_artist_id" not in outbox()[-1]["data"]


def test_cambiar_horario_y_escenario(client):
    # fuera de fechas, fin antes que inicio y solape (slot_0002 empieza a las 22:00)
    assert client.patch("/api/v1/slots/slot_0001", json={"end": "2027-05-02T10:00:00+02:00"}, headers=ADMIN).status_code == 400
    assert client.patch("/api/v1/slots/slot_0001", json={"start": "2027-04-30T21:45:00+02:00"}, headers=ADMIN).status_code == 400
    assert client.patch("/api/v1/slots/slot_0001", json={"end": "2027-04-30T22:30:00+02:00"}, headers=ADMIN).status_code == 409
    r = client.patch("/api/v1/slots/slot_0001", json={"start": "2027-04-30T19:00:00+02:00", "end": "2027-04-30T20:30:00+02:00"},
                     headers=ADMIN)
    assert r.status_code == 200 and r.json()["start"].startswith("2027-04-30T19:00:00") and r.json()["version"] == 3
    assert outbox()[-1]["data"]["start"] == "2027-04-30T19:00:00+02:00"
    # escenario: debe ser un escenario del evento segun C4
    assert client.patch("/api/v1/slots/slot_0001", json={"stage_id": "stage_madrid_main"}, headers=ADMIN).status_code == 409
    clientes = ClientesSimulados()
    clientes.escenarios_c4["event_brasil"].add("stage_brasil_2")
    set_clientes(clientes)
    r = client.patch("/api/v1/slots/slot_0001", json={"stage_id": "stage_brasil_2"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["stage_id"] == "stage_brasil_2"


def test_actuacion_de_evento_finalizado_no_se_modifica(client):
    r = client.patch("/api/v1/slots/slot_0003", json={"status": "cancelled"}, headers=ADMIN)
    assert r.status_code == 409 and "finalizado" in r.json()["error"]
    assert outbox() == []


# ------------------------------------------------------------------ Interno (I-12)

def test_actuaciones_de_un_artista_para_c7(client):
    url = "/api/v1/artists/artist_echo/slots"
    assert client.get(url).status_code == 401
    r = client.get(url, headers=C7)
    assert r.status_code == 200 and [s["slot_id"] for s in r.json()] == ["slot_0002"]
    assert client.get("/api/v1/artists/artist_sin_slots/slots", headers=C7).json() == []         # sin 404
    client.patch("/api/v1/slots/slot_0002", json={"status": "cancelled"}, headers=ADMIN)
    assert client.get(url, headers=C7).json() == []
    # only_active=false: se llama a la logica directamente (el apis/ generado de C2 aun tiene StrictBool;
    # se arregla regenerando con servicios/generar.py c2)
    marca = _contexto.set(Contexto("c7", "service"))
    try:
        todos = asyncio.run(Interno().list_artist_slots("artist_echo", False))
    finally:
        _contexto.reset(marca)
    assert [s.slot_id for s in todos] == ["slot_0002"] and todos[0].status.value == "cancelled"
    assert client.get("/api/v1/artists/artist_nova/slots", headers=C7).json()[0]["slot_id"] == "slot_0003"
