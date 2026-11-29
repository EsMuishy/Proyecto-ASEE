"""Pruebas de los DAO de Firebase de C7 con el Firestore falso (sin red ni clave de servicio)."""
import copy
import uuid
from datetime import timedelta

import pytest

from c7_analitica.dao.factory import set_factory
from c7_analitica.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c7_analitica.impl.clientes import set_clientes
from c7_analitica.impl.comun import crear_token
from firestore_falso import ConectorFalso

ADMIN = {"Authorization": f"Bearer {crear_token('u_admin', 'admin')}"}
CLIENTE = {"Authorization": f"Bearer {crear_token('demo_client', 'client')}"}
BROKER = {"Authorization": f"Bearer {crear_token('publicador', 'publicador')}"}


@pytest.fixture
def db():
    conector = ConectorFalso()
    factoria = FirebaseDAOFactory(conector)
    set_factory(factoria)
    set_clientes(None)
    yield conector.db.datos
    set_factory(None)
    set_clientes(None)


def evento(tipo, source, aggregate_id, version, data, uuid_=None, occurred_at="2026-10-05T10:30:00Z"):
    return {"event_uuid": uuid_ or str(uuid.uuid4()), "type": tipo, "version": 1, "occurred_at": occurred_at,
            "source": source, "aggregate_id": aggregate_id, "aggregate_version": version, "data": data}


def enviar(client, *eventos):
    for e in eventos:
        r = client.post("/api/v1/domain-events", json=e, headers=BROKER)
        assert r.status_code == 204, r.text


def venta(ticket="tk_1", user="demo_client", event_id="event_brasil", pass_id="pass3", price=120.0, **extra):
    return evento("EntradaVendida", "C5", ticket, 1, {"ticket_id": ticket, "user_id": user, "event_id": event_id,
                                                      "pass_id": pass_id, "price": price}, **extra)


def publicar(event_id="event_brasil", version=1):
    return evento("EventoPublicado", "C2", event_id, version, {"event_id": event_id, "name": "Subsonic Brasil",
                                                              "date": "2027-04-30", "location": "Itu", "status": "published"})


def test_la_ingesta_guarda_las_vistas_y_la_marca_en_firestore(client, db):
    e = venta(occurred_at="2026-09-11T09:00:00Z")
    enviar(client, publicar(), e)
    doc = db["stats_event_sales/event_brasil"]
    assert doc["tickets_sold"] == 1 and doc["revenue"] == 120.0 and doc["name"] == "Subsonic Brasil"
    assert doc["sales_by_day"] == {"2026-09-11": {"tickets": 1, "revenue": 120.0}}
    marca = db[f"processed_events/{e['event_uuid']}"]
    assert marca["type"] == "EntradaVendida" and marca["expires_at"] - marca["processed_at"] == timedelta(days=30)


def test_un_duplicado_no_se_cuenta_dos_veces(client, db):
    e = venta()
    enviar(client, e, e)
    assert db["stats_event_sales/event_brasil"]["tickets_sold"] == 1
    assert len([k for k in db if k.startswith("processed_events/")]) == 1
    marca = db[f"processed_events/{e['event_uuid']}"]
    db[f"processed_events/{e['event_uuid']}"] = {**marca, "expires_at": marca["processed_at"]}       # TTL cumplido
    enviar(client, e)
    assert db["stats_event_sales/event_brasil"]["tickets_sold"] == 2


def test_si_la_logica_falla_no_se_escribe_nada(client, db):
    from c7_analitica.dao.factory import get_factory
    dao = get_factory().getIngestDAO()

    def aplicar(vista):
        vista.set("stats_merch", "merch1", {"orders": 1})
        raise RuntimeError("fallo")

    with pytest.raises(RuntimeError):
        dao.procesar("uuid-1", "PedidoRealizado", aplicar)
    assert db == {}                                                       # ni cambios ni marca: el publicador reintentara


def test_la_vista_ve_sus_propias_escrituras_y_los_borrados(client, db):
    from c7_analitica.dao.factory import get_factory
    db["stats_spaces/a"] = {"spaces": {"s1": 1}}
    db["stats_spaces/b"] = {"spaces": {}}
    visto = {}

    def aplicar(vista):
        vista.set("stats_spaces", "c", {"spaces": {"s2": 2}})
        vista.delete("stats_spaces", "a")
        visto.update(vista.lista("stats_spaces"))
        visto["a_borrado"] = vista.get("stats_spaces", "a")
        visto["c_nuevo"] = vista.get("stats_spaces", "c")

    assert get_factory().getIngestDAO().procesar("uuid-2", "X", aplicar) is True
    assert set(visto) >= {"b", "c"} and "a" not in visto and visto["a_borrado"] is None and visto["c_nuevo"] == {"spaces": {"s2": 2}}
    assert "stats_spaces/a" not in db and db["stats_spaces/c"] == {"spaces": {"s2": 2}}


def test_espacios_entre_documentos(client, db):
    esp = evento("EspacioActualizado", "C4", "sp9", 1, {"space_id": "sp9", "event_id": "event_brasil", "space_type": "vip",
                                                       "rentable": True, "price": 500.0})
    sol = evento("AlquilerSolicitado", "C4", "rent1", 1, {"rental_id": "rent1", "space_id": "sp9", "provider_id": "p"})
    enviar(client, sol)
    assert db["stats_spaces/_sin_evento"]["spaces"]["sp9"]["status"] == "requested"
    enviar(client, esp)
    assert "stats_spaces/_sin_evento" not in db                         # el documento vacio se borra
    assert db["stats_spaces/event_brasil"]["spaces"]["sp9"]["status"] == "requested"
    s = client.get("/api/v1/stats/summary", headers=ADMIN).json()
    assert s["spaces"]["total"] == 1 and s["spaces"]["by_status"] == {"free": 0, "requested": 1, "rented": 0}


def test_consentimiento_y_afinidad_en_firestore(client, db):
    enviar(client, evento("ArtistaActualizado", "C3", "artist_lumen", 1, {"artist_id": "artist_lumen",
                                                                          "musicgenre": "house", "status": "active"}),
           evento("SlotProgramado", "C2", "slot_1", 1, {"slot_id": "slot_1", "event_id": "event_brasil",
                                                       "artist_id": "artist_lumen", "stage_id": "s",
                                                       "start": "2027-04-30T20:00:00+02:00",
                                                       "end": "2027-04-30T21:00:00+02:00", "status": "scheduled"}),
           publicar())
    enviar(client, venta(ticket="tk_0", user="sin_consentimiento"))
    assert "user_affinity/sin_consentimiento" not in db
    enviar(client, evento("PreferenciasPrivacidadCambiadas", "C1", "demo_client", 2,
                          {"user_id": "demo_client", "recommendations_opt_in": True}), venta())
    assert db["user_affinity/demo_client"]["genres"] == {"house": 1}
    p = client.get("/api/v1/recommendations/me", headers=CLIENTE).json()
    assert [(a["artist_id"], a["reason"]) for a in p["artists"]] == [("artist_lumen", "affinity")]
    assert [e["event_id"] for e in p["events"]] == ["event_brasil"]
    enviar(client, evento("PreferenciasPrivacidadCambiadas", "C1", "demo_client", 3,
                          {"user_id": "demo_client", "recommendations_opt_in": False}))
    assert "user_affinity/demo_client" not in db


def test_estadisticas_leidas_de_firestore(client, db):
    enviar(client, publicar(),
           evento("AbonoActualizado", "C5", "pass3", 1, {"pass_id": "pass3", "event_id": "event_brasil", "name": "Day Pass",
                                                        "price": 120.0, "quota": 200}),
           venta(occurred_at="2026-09-10T09:00:00Z"), venta(ticket="tk_2", occurred_at="2026-09-11T09:00:00Z"),
           evento("PedidoRealizado", "C6", "ord_1", 1, {"order_id": "ord_1", "user_id": "u", "merch_id": "merch1",
                                                       "quantity": 2, "price": 25.0}),
           evento("UsuarioRegistrado", "C1", "u1", 1, {"user_id": "u1", "role": "client"}))
    e = client.get("/api/v1/stats/events/event_brasil?granularity=week", headers=ADMIN).json()
    assert e["tickets_sold"] == 2 and e["quota_total"] == 200 and e["occupancy"] == 1.0
    assert e["sales_series"] == [{"period": "2026-09-07", "tickets": 2, "revenue": 240.0}]
    s = client.get("/api/v1/stats/summary", headers=ADMIN).json()
    assert s["total_revenue"] == 290.0 and s["users"] == {"total": 1, "by_role": {"client": 1}}
    assert s["tickets"]["top_passes"] == [{"pass": "Day Pass (Subsonic Brasil)", "count": 2}]
    assert client.get("/api/v1/stats/merch", headers=ADMIN).json() == [
        {"merch_id": "merch1", "name": "merch1", "units": 2, "revenue": 50.0}]
    assert client.get("/api/v1/stats/events/no_existe", headers=ADMIN).status_code == 404
