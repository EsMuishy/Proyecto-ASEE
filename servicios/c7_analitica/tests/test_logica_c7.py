"""Pruebas de la logica de negocio de C7 con los datos de prueba en memoria."""
import copy
import uuid

import pytest

from c7_analitica.dao.colecciones import PROCESSED_EVENTS, STATS_EVENT_SALES, USER_AFFINITY
from c7_analitica.dao.memory import memory_store as store
from c7_analitica.impl.clientes import ClientesSimulados, set_clientes
from c7_analitica.impl.comun import crear_token


def como(user_id, role):
    return {"Authorization": f"Bearer {crear_token(user_id, role)}"}


ADMIN = como("u_admin", "admin")
CLIENTE = como("demo_client", "client")
BROKER = como("publicador", "publicador")


@pytest.fixture(autouse=True)
def datos_limpios():
    copia = copy.deepcopy(store.DB)
    set_clientes(None)
    yield
    store.DB.clear()
    store.DB.update(copia)
    set_clientes(None)


def evento(tipo, source, aggregate_id, version, data, uuid_=None, occurred_at="2026-10-05T10:30:00Z"):
    return {"event_uuid": uuid_ or str(uuid.uuid4()), "type": tipo, "version": 1, "occurred_at": occurred_at,
            "source": source, "aggregate_id": aggregate_id, "aggregate_version": version, "data": data}


def enviar(client, *eventos, headers=BROKER):
    for e in eventos:
        r = client.post("/api/v1/domain-events", json=e, headers=headers)
        assert r.status_code == 204, r.text


def venta(ticket="tk_1", user="demo_client", event_id="event_brasil", pass_id="pass3", price=120.0, **extra):
    return evento("EntradaVendida", "C5", ticket, 1, {"ticket_id": ticket, "user_id": user, "event_id": event_id,
                                                      "pass_id": pass_id, "price": price}, **extra)


def doc_evento(event_id):
    return store.DB[STATS_EVENT_SALES][event_id]


# ------------------------------------------------------------------ Ingesta: sobre, tipos, idempotencia

def test_ingesta_exige_autenticacion_y_valida_el_sobre(client):
    e = venta()
    assert client.post("/api/v1/domain-events", json=e).status_code == 401
    assert client.post("/api/v1/domain-events", json={"hola": 1}, headers=BROKER).status_code == 400
    # EV-17 EventoCreado no lo consume C7
    creado = evento("EventoCreado", "C2", "event_x", 1, {"event_id": "event_x", "name": "X", "date": "2027-01-01",
                                                          "end_date": "2027-01-01", "status": "draft"})
    assert client.post("/api/v1/domain-events", json=creado, headers=BROKER).status_code == 400
    assert client.post("/api/v1/domain-events", json={**e, "version": 2}, headers=BROKER).status_code == 400
    assert client.post("/api/v1/domain-events", json={**e, "data": {"ticket_id": "tk"}}, headers=BROKER).status_code == 400
    assert store.DB[PROCESSED_EVENTS] == {}


def test_un_evento_se_cuenta_una_sola_vez(client):
    e = venta()
    enviar(client, e, e, e)                                     # el publicador entrega al menos una vez
    assert doc_evento("event_brasil")["tickets_sold"] == 2 and doc_evento("event_brasil")["revenue"] == 240.0
    assert list(store.DB[PROCESSED_EVENTS]) == [e["event_uuid"]]
    marca = store.DB[PROCESSED_EVENTS][e["event_uuid"]]
    assert (marca["expires_at"] - marca["processed_at"]).days == 30     # caduca a los 30 dias
    enviar(client, venta(ticket="tk_2"))
    assert doc_evento("event_brasil")["tickets_sold"] == 3


def test_un_uuid_caducado_se_procesa_otra_vez(client):
    e = venta()
    enviar(client, e)
    store.DB[PROCESSED_EVENTS][e["event_uuid"]]["expires_at"] = store.DB[PROCESSED_EVENTS][e["event_uuid"]]["processed_at"]
    enviar(client, e)
    assert doc_evento("event_brasil")["tickets_sold"] == 3


# ------------------------------------------------------------------ Proyecciones

def test_entradas_vendidas_y_canceladas(client):
    enviar(client, venta(price=120.0), venta(ticket="tk_2", price=80.0))
    d = doc_evento("event_brasil")
    assert (d["tickets_sold"], d["revenue"], d["passes"]["pass3"]["sold"]) == (3, 320.0, 3)
    enviar(client, evento("CancelacionSolicitada", "C5", "tk_2", 2, {"ticket_id": "tk_2", "user_id": "demo_client"}))
    assert doc_evento("event_brasil")["tickets_sold"] == 3                       # solo se solicita
    enviar(client, evento("EntradaCancelada", "C5", "tk_2", 3, {"ticket_id": "tk_2", "event_id": "event_brasil",
                                                                 "pass_id": "pass3", "price": 80.0}))
    d = doc_evento("event_brasil")
    assert (d["tickets_sold"], d["tickets_cancelled"], d["revenue"], d["passes"]["pass3"]["sold"]) == (2, 1, 240.0, 2)
    assert d["updated_at"] == "2026-10-05T10:30:00+00:00"


def test_venta_de_un_evento_aun_desconocido_crea_el_documento(client):
    enviar(client, venta(event_id="event_nuevo", pass_id="p9", price=50.0))
    d = doc_evento("event_nuevo")
    assert d["name"] is None and d["tickets_sold"] == 1 and d["status"] is None
    enviar(client, evento("EventoPublicado", "C2", "event_nuevo", 2, {"event_id": "event_nuevo", "name": "Nuevo",
                                                                      "date": "2027-02-01", "location": "Sevilla",
                                                                      "status": "published"}))
    d = doc_evento("event_nuevo")
    assert d["name"] == "Nuevo" and d["tickets_sold"] == 1 and d["end_date"] == "2027-02-01" and d["version"] == 2


def test_estado_de_evento_y_escaleta_respeta_las_versiones(client):
    base = {"event_id": "event_brasil", "date": "2027-05-01", "end_date": "2027-05-01", "location": "Itu"}
    enviar(client, evento("EventoModificado", "C2", "event_brasil", 3, {**base, "name": "Brasil v3", "status": "published"}))
    enviar(client, evento("EventoModificado", "C2", "event_brasil", 2, {**base, "name": "Viejo", "status": "draft"}))
    assert doc_evento("event_brasil")["name"] == "Brasil v3" and doc_evento("event_brasil")["status"] == "published"
    slot = {"slot_id": "slot_0001", "event_id": "event_brasil", "artist_id": "artist_vortex", "stage_id": "s",
            "start": "2027-04-30T20:00:00+02:00", "end": "2027-04-30T21:00:00+02:00", "status": "confirmed",
            "previous_artist_id": "artist_lumen"}
    enviar(client, evento("SlotModificado", "C2", "slot_0001", 3, slot))
    enviar(client, evento("SlotProgramado", "C2", "slot_0001", 1, {**slot, "artist_id": "artist_echo"}))   # mas viejo
    assert doc_evento("event_brasil")["slots"]["slot_0001"]["artist_id"] == "artist_vortex"
    assert doc_evento("event_brasil")["slots"]["slot_0001"]["version"] == 3


def test_abonos_y_cupo_total(client):
    ab = lambda v, quota: evento("AbonoActualizado", "C5", "pass4", v, {"pass_id": "pass4", "event_id": "event_brasil",
                                                                       "name": "Weekend", "price": 200.0, "quota": quota})
    enviar(client, ab(1, 300))
    assert doc_evento("event_brasil")["quota_total"] == 800                       # 500 (pass3) + 300
    enviar(client, ab(2, 400), ab(1, 50))                                          # la version 1 ya no vale
    assert doc_evento("event_brasil")["quota_total"] == 900
    assert doc_evento("event_brasil")["passes"]["pass4"]["name"] == "Weekend"


def test_pedidos_y_stock(client):
    enviar(client, evento("PedidoRealizado", "C6", "ord_1", 1, {"order_id": "ord_1", "user_id": "u", "merch_id": "merch1",
                                                               "quantity": 3, "price": 25.0}))
    enviar(client, evento("PedidoRealizado", "C6", "ord_2", 1, {"order_id": "ord_2", "user_id": "u", "merch_id": "merch2",
                                                               "quantity": 1, "price": 32.0}))
    enviar(client, evento("StockAgotado", "C6", "merch1", 2, {"merch_id": "merch1"}))
    m1, m2 = store.DB["stats_merch"]["merch1"], store.DB["stats_merch"]["merch2"]
    assert (m1["orders"], m1["units"], m1["revenue"], m1["stock_out"]) == (2, 5, 125.0, True)    # + el pedido demo
    assert (m2["orders"], m2["units"], m2["revenue"], m2["stock_out"]) == (1, 1, 32.0, False)


def test_usuarios_por_rol(client):
    enviar(client, evento("UsuarioRegistrado", "C1", "u1", 1, {"user_id": "u1", "role": "client"}))
    enviar(client, evento("RolCambiado", "C1", "u1", 2, {"user_id": "u1", "old_role": "client", "new_role": "provider"}))
    assert store.DB["stats_users"]["roles"]["by_role"] == {"client": 1, "provider": 4, "admin": 1}


def test_espacios_alquileres_y_orden_de_llegada(client):
    esp = lambda v, rentable=True, price=500.0: evento("EspacioActualizado", "C4", "sp9", v, {
        "space_id": "sp9", "event_id": "event_brasil", "space_type": "vip", "rentable": rentable, "price": price})
    sol = lambda: evento("AlquilerSolicitado", "C4", "rent1", 1, {"rental_id": "rent1", "space_id": "sp9", "provider_id": "p"})
    # el alquiler llega antes que el espacio: queda "sin evento" y se completa al llegar EV-18
    enviar(client, sol())
    assert store.DB["stats_spaces"]["_sin_evento"]["spaces"]["sp9"]["status"] == "requested"
    enviar(client, esp(1))
    assert "_sin_evento" not in store.DB["stats_spaces"]
    sp = store.DB["stats_spaces"]["event_brasil"]["spaces"]["sp9"]
    assert (sp["status"], sp["space_type"], sp["rentable"], sp["price"]) == ("requested", "vip", True, 500.0)
    enviar(client, evento("EspacioAlquilado", "C4", "rent1", 2, {"rental_id": "rent1", "space_id": "sp9",
                                                                "event_id": "event_brasil", "provider_id": "p", "price": 500.0}))
    sp = store.DB["stats_spaces"]["event_brasil"]["spaces"]["sp9"]
    assert (sp["status"], sp["rental_price"]) == ("rented", 500.0)
    enviar(client, sol())                                                          # duplicado con otro uuid: version vieja
    assert store.DB["stats_spaces"]["event_brasil"]["spaces"]["sp9"]["status"] == "rented"
    enviar(client, esp(2, price=600.0))                                           # cambia el precio, mantiene el estado
    sp = store.DB["stats_spaces"]["event_brasil"]["spaces"]["sp9"]
    assert (sp["status"], sp["price"], sp["rental_price"]) == ("rented", 600.0, 500.0)
    enviar(client, evento("AlquilerRechazado", "C4", "rent2", 2, {"rental_id": "rent2", "space_id": "sp9"}))
    assert store.DB["stats_spaces"]["event_brasil"]["spaces"]["sp9"]["status"] == "rented"   # rechazo de otro alquiler


def test_artista_y_consentimiento(client):
    enviar(client, evento("ArtistaActualizado", "C3", "artist_nova", 2, {"artist_id": "artist_nova", "musicgenre": "house",
                                                                         "status": "archived"}))
    assert store.DB["stats_artists"]["artist_nova"] == {"musicgenre": "house", "status": "archived", "version": 2}
    prefs = lambda v, ok: evento("PreferenciasPrivacidadCambiadas", "C1", "demo_client", v,
                                 {"user_id": "demo_client", "recommendations_opt_in": ok})
    enviar(client, prefs(2, True))
    assert store.DB[USER_AFFINITY]["demo_client"]["opt_in"] is True
    enviar(client, venta())                                                       # brasil: lumen (house) y echo (trance)
    assert store.DB[USER_AFFINITY]["demo_client"]["genres"] == {"house": 1, "trance": 1}
    enviar(client, venta(ticket="tk_9", user="otro_usuario"))                      # sin consentimiento: no se guarda nada
    assert list(store.DB[USER_AFFINITY]) == ["demo_client"]
    enviar(client, prefs(3, False))                                               # RN-C7-05: se borra la afinidad
    assert store.DB[USER_AFFINITY] == {}


# ------------------------------------------------------------------ Estadisticas

def test_resumen_global_solo_admin(client):
    assert client.get("/api/v1/stats/summary").status_code == 401
    assert client.get("/api/v1/stats/summary", headers=CLIENTE).status_code == 403
    r = client.get("/api/v1/stats/summary", headers=ADMIN)
    assert r.status_code == 200
    s = r.json()
    assert s["total_revenue"] == 469.0                                             # 299 + 120 entradas + 50 merch
    assert s["tickets"]["sold"] == 2 and s["tickets"]["revenue"] == 419.0
    assert s["tickets"]["by_status"] == {"active": 2, "cancelled": 0}
    assert s["tickets"]["by_event"] == [{"event": "Subsonic Belgium", "count": 1, "revenue": 299.0},
                                        {"event": "Subsonic Brasil", "count": 1, "revenue": 120.0}]
    assert sorted(p["pass"] for p in s["tickets"]["top_passes"]) == ["Day Pass (Subsonic Brasil)",
                                                                   "Full Madness (Subsonic Belgium)"]
    assert s["spaces"] == {"total": 5, "by_status": {"free": 4, "requested": 1, "rented": 0},   # sin los escenarios
                           "occupancy": 0.0, "rental_revenue": 0.0}
    assert s["merch"] == {"orders": 1, "units": 2, "revenue": 50.0, "top_products": [{"name": "merch1", "units": 2}]}
    assert s["users"] == {"total": 5, "by_role": {"client": 1, "provider": 3, "admin": 1}}


def test_resumen_limitado_a_un_evento(client):
    s = client.get("/api/v1/stats/summary?event_id=event_brasil", headers=ADMIN).json()
    assert s["tickets"]["sold"] == 1 and s["tickets"]["revenue"] == 120.0 and s["spaces"]["total"] == 3
    assert s["merch"]["units"] == 0 and s["total_revenue"] == 120.0
    s = client.get("/api/v1/stats/summary?event_id=no_existe", headers=ADMIN).json()
    assert s["total_revenue"] == 0 and s["tickets"]["by_event"] == [] and s["spaces"]["total"] == 0


def test_metricas_de_un_evento_y_serie_de_ventas(client):
    assert client.get("/api/v1/stats/events/event_brasil").status_code == 401
    assert client.get("/api/v1/stats/events/event_brasil", headers=CLIENTE).status_code == 403
    assert client.get("/api/v1/stats/events/no_existe", headers=ADMIN).status_code == 404
    assert client.get("/api/v1/stats/events/event_brasil?granularity=mes", headers=ADMIN).status_code == 400
    enviar(client, venta(occurred_at="2026-09-11T09:00:00Z", price=100.0),         # viernes de la misma semana que el 10-09
           venta(ticket="tk_2", occurred_at="2026-09-16T09:00:00Z", price=60.0))
    r = client.get("/api/v1/stats/events/event_brasil", headers=ADMIN)
    assert r.status_code == 200
    e = r.json()
    assert (e["tickets_sold"], e["tickets_cancelled"], e["revenue"], e["quota_total"]) == (3, 0, 280.0, 500)
    assert e["occupancy"] == 0.6 and e["updated_at"].startswith("2026-09-16T09:00:00")
    assert e["sales_series"] == [{"period": "2026-09-10", "tickets": 1, "revenue": 120.0},
                                 {"period": "2026-09-11", "tickets": 1, "revenue": 100.0},
                                 {"period": "2026-09-16", "tickets": 1, "revenue": 60.0}]
    semanal = client.get("/api/v1/stats/events/event_brasil?granularity=week", headers=ADMIN).json()["sales_series"]
    assert semanal == [{"period": "2026-09-07", "tickets": 2, "revenue": 220.0},
                       {"period": "2026-09-14", "tickets": 1, "revenue": 60.0}]
    sin_cupo = client.get("/api/v1/stats/events/event_madrid", headers=ADMIN).json()
    assert sin_cupo["tickets_sold"] == 0 and sin_cupo.get("occupancy") is None and sin_cupo["quota_total"] == 0


def test_ventas_por_producto(client):
    assert client.get("/api/v1/stats/merch", headers=CLIENTE).status_code == 403
    assert client.get("/api/v1/stats/merch").status_code == 401
    enviar(client, evento("PedidoRealizado", "C6", "ord_2", 1, {"order_id": "ord_2", "user_id": "u", "merch_id": "merch2",
                                                               "quantity": 5, "price": 32.0}))
    r = client.get("/api/v1/stats/merch", headers=ADMIN)
    assert r.status_code == 200
    assert r.json() == [{"merch_id": "merch2", "name": "merch2", "units": 5, "revenue": 160.0},
                        {"merch_id": "merch1", "name": "merch1", "units": 2, "revenue": 50.0}]


# ------------------------------------------------------------------ Recomendaciones

def test_artistas_parecidos_por_genero_y_evento_compartido(client):
    r = client.get("/api/v1/recommendations/artists/artist_lumen")                  # publico, sin token
    assert r.status_code == 200
    assert [(a["artist_id"], a["reason"]) for a in r.json()] == [("artist_echo", "shared_event")]   # nadie mas es house
    assert r.json()[0]["name"] == "Echo Drift" and r.json()[0]["score"] == 0.5 and r.json()[0]["musicgenre"] == "trance"
    clientes = ClientesSimulados()
    clientes.artistas_c3["artist_echo"]["musicgenre"] = "house"                     # ahora Echo es del mismo genero
    clientes.artistas_c3["artist_solace"]["musicgenre"] = "house"
    set_clientes(clientes)
    r = client.get("/api/v1/recommendations/artists/artist_lumen").json()
    assert [(a["artist_id"], a["reason"], a["score"]) for a in r] == [("artist_echo", "same_genre", 1.0),     # y comparte evento
                                                                      ("artist_solace", "same_genre", 0.8)]
    assert [a["artist_id"] for a in client.get("/api/v1/recommendations/artists/artist_lumen?limit=1").json()] == ["artist_echo"]
    assert client.get("/api/v1/recommendations/artists/artist_lumen?limit=0").status_code == 400
    assert client.get("/api/v1/recommendations/artists/artist_lumen?limit=21").status_code == 400


def test_recomendaciones_de_artista_errores_y_degradacion(client):
    assert client.get("/api/v1/recommendations/artists/no_existe").status_code == 404
    clientes = ClientesSimulados()
    clientes.c2_disponible = False                                                  # degradacion parcial: solo genero
    clientes.artistas_c3["artist_echo"]["musicgenre"] = "house"
    set_clientes(clientes)
    r = client.get("/api/v1/recommendations/artists/artist_lumen")
    assert r.status_code == 200 and [a["artist_id"] for a in r.json()] == ["artist_echo"]
    clientes.c2_disponible = True
    clientes.c3_disponible = False
    r = client.get("/api/v1/recommendations/artists/artist_lumen")
    assert r.status_code == 503 and r.json()["code"] == "SERVICE_UNAVAILABLE"


def test_recomendaciones_personales_solo_para_clientes(client):
    assert client.get("/api/v1/recommendations/me").status_code == 401
    assert client.get("/api/v1/recommendations/me", headers=ADMIN).status_code == 403


def test_recomendaciones_genericas_sin_consentimiento(client):
    enviar(client, venta(price=120.0), venta(ticket="tk_2"))                         # brasil es el mas vendido
    r = client.get("/api/v1/recommendations/me", headers=CLIENTE)
    assert r.status_code == 200
    p = r.json()
    assert [e["event_id"] for e in p["events"]] == ["event_brasil"]                  # madrid es borrador, belgium ya paso
    assert p["events"][0]["name"] == "Subsonic Brasil" and p["events"][0]["date"] == "2027-04-30" and p["events"][0]["score"] == 1.0
    assert [a["artist_id"] for a in p["artists"]] == ["artist_lumen", "artist_echo"]
    assert p["slots"][0]["slot_id"] == "slot_0001" and p["slots"][0]["artist_id"] == "artist_lumen"
    assert len(client.get("/api/v1/recommendations/me?limit=1", headers=CLIENTE).json()["artists"]) == 1


def test_recomendaciones_por_afinidad_con_consentimiento(client):
    enviar(client, evento("PreferenciasPrivacidadCambiadas", "C1", "demo_client", 2,
                          {"user_id": "demo_client", "recommendations_opt_in": True}))
    enviar(client, evento("ArtistaActualizado", "C3", "artist_echo", 2, {"artist_id": "artist_echo", "musicgenre": "trance",
                                                                         "status": "active"}))
    # lo compra para brasil (house + trance); una segunda compra de un evento con solo trance pesa mas en trance
    enviar(client, venta(), venta(ticket="tk_2", event_id="event_belgium", pass_id="pass1", price=299.0))
    # belgium: nova (techno). Afinidad: house 1, trance 1, techno 1 -> todos pesan igual
    assert store.DB[USER_AFFINITY]["demo_client"]["genres"] == {"house": 1, "trance": 1, "techno": 1}
    enviar(client, venta(ticket="tk_3"))                                             # otra compra de brasil: house y trance = 2
    p = client.get("/api/v1/recommendations/me", headers=CLIENTE).json()
    assert [(a["artist_id"], a["reason"], a["score"]) for a in p["artists"]][:2] == [("artist_echo", "affinity", 1.0),
                                                                                    ("artist_lumen", "affinity", 1.0)]
    assert p["artists"][2]["artist_id"] == "artist_nova" and p["artists"][2]["score"] == 0.5
    assert [e["event_id"] for e in p["events"]] == ["event_brasil"] and p["events"][0]["score"] == 1.0
    assert {s["artist_id"] for s in p["slots"]} == {"artist_lumen", "artist_echo"}
    enviar(client, evento("PreferenciasPrivacidadCambiadas", "C1", "demo_client", 3,
                          {"user_id": "demo_client", "recommendations_opt_in": False}))
    p = client.get("/api/v1/recommendations/me", headers=CLIENTE).json()           # vuelve a ser generica
    assert p["artists"][0]["reason"] == "shared_event"


def test_solo_el_publicador_puede_enviar_eventos(client):
    """POST /domain-events es de uso interno (memoria 7.2): solo lo acepta el publicador. Nadie mas puede
    meter eventos en las estadisticas, por ejemplo una venta falsa, ni saltandose C8."""
    evento = venta(ticket="tk_falsa", price=99999.0)
    assert client.post("/api/v1/domain-events", json=evento).status_code == 401
    for intruso in (CLIENTE, ADMIN, como("c2", "service")):
        assert client.post("/api/v1/domain-events", json=evento, headers=intruso).status_code == 403
    assert client.post("/api/v1/domain-events", json=evento, headers=BROKER).status_code == 204
