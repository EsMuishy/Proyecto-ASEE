"""Pruebas de la logica de negocio de C5 con los datos de prueba en memoria."""
import itertools

from c5_entradas.dao.factory import get_factory
from c5_entradas.impl.comun import crear_token
from c5_entradas.impl.cupo import redistribuir, repartir


def como(user_id, role):
    return {"Authorization": f"Bearer {crear_token(user_id, role)}"}


ADMIN = como("u_admin", "admin")
CLIENTE = como("demo_client", "client")
OTRO = como("u_otro", "client")
PROV = como("u_prov", "provider")
C2 = como("c2", "service")
PUBLICADOR = como("publicador", "publicador")

_versiones = itertools.count(100)


def evento_c2(tipo, event_id, status, fecha="2027-08-01", version=None, name="Evento de prueba"):
    data = {"event_id": event_id, "name": name, "date": fecha, "status": status}
    if tipo != "EventoCreado":
        data["location"] = "Recinto"
    return {"event_uuid": f"{event_id}-{tipo}-{status}", "type": tipo, "version": 1,
            "occurred_at": "2026-10-20T10:00:00Z", "source": "C2", "aggregate_id": event_id,
            "aggregate_version": version or next(_versiones), "data": data}


def publicar(client, event_id, status="published", fecha="2027-08-01", name="Evento de prueba"):
    tipo = {"draft": "EventoCreado", "published": "EventoPublicado"}.get(status, "EventoModificado")
    r = client.post("/api/v1/domain-events", json=evento_c2(tipo, event_id, status, fecha, name=name), headers=PUBLICADOR)
    assert r.status_code == 204


def nuevo_abono(client, event_id="event_brasil", quota=40, price=50.0, **extra):
    r = client.post("/api/v1/passes", json={"event_id": event_id, "name": "Abono de prueba", "price": price,
                                            "quota": quota, **extra}, headers=ADMIN)
    assert r.status_code == 201, r.json()
    return r.json()


def comprar(client, pass_id, quien=CLIENTE):
    return client.post("/api/v1/tickets", json={"pass_id": pass_id}, headers=quien)


def eventos():
    return get_factory().getOutboxDAO().get_events()


def shards(pass_id):
    return get_factory().getPassDAO().get_shards(pass_id)


# ------------------------------------------------------------------ Cupo (ADR-18)

def test_reparto_del_cupo():
    assert repartir(500) == [25] * 20
    assert repartir(43) == [3, 3, 3] + [2] * 17 and sum(repartir(43)) == 43
    nuevo = redistribuir({"0": {"quota": 5, "sold": 5}, "1": {"quota": 5, "sold": 1}}, 10)
    assert nuevo == {"0": 7, "1": 3} and sum(nuevo.values()) == 10      # nunca por debajo de sold


# ------------------------------------------------------------------ Abonos

def test_abonos_de_un_evento_y_visibilidad(client):
    r = client.get("/api/v1/events/event_brasil/passes")
    assert r.status_code == 200 and r.json()[0]["pass_id"] == "pass3" and r.json()[0]["quota"] == 500
    nuevo_abono(client, "event_madrid")                                   # borrador
    assert client.get("/api/v1/events/event_madrid/passes").json() == []
    assert client.get("/api/v1/events/event_madrid/passes", headers=CLIENTE).json() == []
    assert len(client.get("/api/v1/events/event_madrid/passes", headers=ADMIN).json()) >= 1
    assert client.get("/api/v1/events/no_existe/passes").json() == []
    # Pase no valido: 401, no se trata como anonimo
    r = client.get("/api/v1/events/event_brasil/passes", headers={"Authorization": "Bearer basura"})
    assert r.status_code == 401


def test_crear_abono(client):
    cuerpo = {"event_id": "event_brasil", "name": "VIP", "price": 200.0, "quota": 43}
    assert client.post("/api/v1/passes", json=cuerpo).status_code == 401
    assert client.post("/api/v1/passes", json=cuerpo, headers=CLIENTE).status_code == 403
    antes = len(eventos())
    r = client.post("/api/v1/passes", json=cuerpo, headers=ADMIN)
    assert r.status_code == 201 and r.json()["available"] == 43
    p = r.json()
    s = shards(p["pass_id"])
    assert len(s) == 20 and sum(x["quota"] for x in s.values()) == 43 and all(x["sold"] == 0 for x in s.values())
    [ev] = eventos()[antes:]
    assert ev["type"] == "AbonoActualizado" and ev["aggregate_version"] == 1
    assert ev["data"] == {"pass_id": p["pass_id"], "event_id": "event_brasil", "name": "VIP", "price": 200.0, "quota": 43}


def test_crear_abono_segun_evento_y_validaciones(client):
    base = {"name": "X", "price": 1.0, "quota": 10}
    assert client.post("/api/v1/passes", json={**base, "event_id": "event_belgium"}, headers=ADMIN).status_code == 409
    assert client.post("/api/v1/passes", json={**base, "event_id": "no_llegado"}, headers=ADMIN).status_code == 409
    assert client.post("/api/v1/passes", json={**base, "event_id": "event_brasil", "quota": 0}, headers=ADMIN).status_code == 400
    assert client.post("/api/v1/passes", json={**base, "event_id": "event_brasil", "price": -1}, headers=ADMIN).status_code == 400
    assert client.post("/api/v1/passes", json={**base, "event_id": "event_brasil", "name": " "}, headers=ADMIN).status_code == 400


def test_ver_abono(client):
    assert client.get("/api/v1/passes/pass1").json()["name"] == "Full Madness"
    assert client.get("/api/v1/passes/no_existe").status_code == 404


def test_modificar_abono_y_cupo(client):
    p = nuevo_abono(client, quota=40, price=50.0)
    for _ in range(3):
        assert comprar(client, p["pass_id"]).status_code == 201
    url = f"/api/v1/passes/{p['pass_id']}"
    r = client.patch(url, json={"quota": 10}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["quota"] == 10 and r.json()["available"] == 7
    s = shards(p["pass_id"])
    assert sum(x["quota"] for x in s.values()) == 10 and all(x["quota"] >= x["sold"] for x in s.values())
    r = client.patch(url, json={"quota": 2}, headers=ADMIN)
    assert r.status_code == 409 and r.json()["details"] == {"sold": 3}
    # Dejar de vender: quota = vendidas
    assert client.patch(url, json={"quota": 3}, headers=ADMIN).json()["available"] == 0
    assert comprar(client, p["pass_id"]).status_code == 409
    assert client.patch(url, json={}, headers=ADMIN).status_code == 400
    assert client.patch(url, json={"price": None}, headers=ADMIN).status_code == 400
    assert client.patch(url, json={"price": 1}, headers=CLIENTE).status_code == 403
    assert client.patch("/api/v1/passes/no_existe", json={"price": 1}, headers=ADMIN).status_code == 404
    assert client.patch("/api/v1/passes/pass1", json={"price": 1}, headers=ADMIN).status_code == 409   # finished


def test_cambiar_precio_no_toca_las_vendidas(client):
    p = nuevo_abono(client, price=80.0)
    entrada = comprar(client, p["pass_id"]).json()
    antes = len(eventos())
    client.patch(f"/api/v1/passes/{p['pass_id']}", json={"price": 95.0}, headers=ADMIN)
    assert eventos()[antes]["type"] == "AbonoActualizado" and eventos()[antes]["aggregate_version"] == 2
    assert client.get(f"/api/v1/tickets/{entrada['ticket_id']}", headers=CLIENTE).json()["price"] == 80.0   # RN-C5-02
    assert comprar(client, p["pass_id"]).json()["price"] == 95.0


# ------------------------------------------------------------------ Compra

def test_comprar_entrada(client):
    p = nuevo_abono(client, price=60.0)
    antes = len(eventos())
    r = comprar(client, p["pass_id"])
    assert r.status_code == 201
    t = r.json()
    assert t["status"] == "active" and t["user_id"] == "demo_client" and t["price"] == 60.0
    assert t["event_name"] == "Subsonic Brasil" and t["event_date"] == "2027-04-30"            # RN-C5-07
    assert t["ticket_id"].startswith("tk_") and t["qr_code"].startswith(f"SUBSONIC-{t['ticket_id']}-")
    assert shards(p["pass_id"])[t["shard_id"]]["sold"] == 1
    assert client.get(f"/api/v1/passes/{p['pass_id']}").json()["available"] == 39
    [ev] = eventos()[antes:]
    assert ev["type"] == "EntradaVendida" and ev["aggregate_id"] == t["ticket_id"]
    assert ev["data"] == {"ticket_id": t["ticket_id"], "user_id": "demo_client", "event_id": "event_brasil",
                          "pass_id": p["pass_id"], "price": 60.0}


def test_nunca_se_vende_por_encima_del_cupo(client):
    p = nuevo_abono(client, quota=5)                          # 15 fragmentos con 0 plazas
    vendidas = [comprar(client, p["pass_id"]) for _ in range(5)]
    assert all(r.status_code == 201 for r in vendidas)
    assert len({r.json()["shard_id"] for r in vendidas}) == 5
    r = comprar(client, p["pass_id"])
    assert r.status_code == 409 and "RN-C5-05" in r.json()["error"]
    assert client.get(f"/api/v1/passes/{p['pass_id']}").json()["available"] == 0


def test_reglas_de_la_compra(client):
    assert comprar(client, "pass3", quien=ADMIN).status_code == 403                 # RN-C5-01
    assert comprar(client, "pass3", quien=PROV).status_code == 403
    assert client.post("/api/v1/tickets", json={"pass_id": "pass3"}).status_code == 401
    assert comprar(client, "no_existe").status_code == 404
    assert comprar(client, "pass1").status_code == 409                             # finished
    publicar(client, "event_borrador_c5", "draft")
    p = nuevo_abono(client, "event_borrador_c5")
    assert "RN-C5-06" in comprar(client, p["pass_id"]).json()["error"]
    publicar(client, "event_borrador_c5", "published")
    assert comprar(client, p["pass_id"]).status_code == 201
    # Publicado pero ya empezado (fecha de hoy o anterior)
    publicar(client, "event_empezado", "published", fecha="2026-01-01")
    p = nuevo_abono(client, "event_empezado")
    r = comprar(client, p["pass_id"])
    assert r.status_code == 409 and "empezado" in r.json()["error"]


# ------------------------------------------------------------------ Consultas y QR

def test_mis_entradas_y_ver_entrada(client):
    mia = comprar(client, "pass3").json()
    comprar(client, "pass3", quien=OTRO)
    mias = client.get("/api/v1/tickets/me", headers=CLIENTE).json()
    assert all(t["user_id"] == "demo_client" for t in mias) and mias[0]["ticket_id"] == mia["ticket_id"]
    assert {"ticket_demo1", "ticket_demo2"} <= {t["ticket_id"] for t in mias}
    assert client.get("/api/v1/tickets/me", headers=ADMIN).status_code == 403
    assert client.get("/api/v1/tickets/me?status=borrado", headers=CLIENTE).status_code == 400
    url = f"/api/v1/tickets/{mia['ticket_id']}"
    assert client.get(url, headers=CLIENTE).status_code == 200
    assert client.get(url, headers=ADMIN).status_code == 200
    assert client.get(url, headers=OTRO).status_code == 403
    assert client.get("/api/v1/tickets/no_existe", headers=ADMIN).status_code == 404


def test_qr(client):
    t = comprar(client, "pass3").json()
    r = client.get(f"/api/v1/tickets/{t['ticket_id']}/qr", headers=CLIENTE)
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    assert r.content.startswith(b"\x89PNG\r\n\x1a\n")
    assert client.get(f"/api/v1/tickets/{t['ticket_id']}/qr", headers=OTRO).status_code == 403
    assert client.get(f"/api/v1/tickets/{t['ticket_id']}/qr", headers=ADMIN).status_code == 403
    assert client.get("/api/v1/tickets/ticket_demo2/qr", headers=CLIENTE).status_code == 200     # de PI, sin qr_code


# ------------------------------------------------------------------ Cancelaciones

def test_pedir_y_aprobar_cancelacion_devuelve_la_plaza(client):
    p = nuevo_abono(client, quota=20, price=70.0)
    t = comprar(client, p["pass_id"]).json()
    url = f"/api/v1/tickets/{t['ticket_id']}/cancellation"
    assert client.post(url, json={}, headers=OTRO).status_code == 403
    antes = len(eventos())
    r = client.post(url, json={"reason": "No puedo ir"}, headers=CLIENTE)
    assert r.status_code == 200 and r.json()["status"] == "cancellation_requested"
    assert eventos()[antes]["type"] == "CancelacionSolicitada" and eventos()[antes]["aggregate_version"] == 2
    assert eventos()[antes]["data"] == {"ticket_id": t["ticket_id"], "user_id": "demo_client"}
    assert client.post(url, json={}, headers=CLIENTE).status_code == 409                  # ya pedida
    assert client.get(f"/api/v1/tickets/{t['ticket_id']}/qr", headers=CLIENTE).status_code == 409
    pendientes = client.get(f"/api/v1/cancellations?event_id=event_brasil&limit=100", headers=ADMIN).json()
    assert t["ticket_id"] in [x["ticket_id"] for x in pendientes]
    r = client.post(f"{url}/resolution", json={"approve": True}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    assert shards(p["pass_id"])[t["shard_id"]]["sold"] == 0                              # RN-C5-04
    assert client.get(f"/api/v1/passes/{p['pass_id']}").json()["available"] == 20
    ev = eventos()[-1]
    assert ev["type"] == "EntradaCancelada" and ev["aggregate_version"] == 3
    assert ev["data"] == {"ticket_id": t["ticket_id"], "event_id": "event_brasil", "pass_id": p["pass_id"], "price": 70.0}
    assert client.post(f"{url}/resolution", json={"approve": True}, headers=ADMIN).status_code == 409
    assert client.get(f"/api/v1/tickets/{t['ticket_id']}/qr", headers=CLIENTE).json()["error"] == "La entrada está cancelada."


def test_rechazar_cancelacion_vuelve_a_active(client):
    t = comprar(client, "pass3").json()
    url = f"/api/v1/tickets/{t['ticket_id']}/cancellation"
    client.post(url, headers=CLIENTE)
    antes = len(eventos())
    r = client.post(f"{url}/resolution", json={"approve": False, "comment": "Fuera de plazo"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["status"] == "active"
    assert len(eventos()) == antes
    assert t["ticket_id"] not in [x["ticket_id"] for x in client.get("/api/v1/cancellations?limit=100", headers=ADMIN).json()]


def test_no_se_cancela_si_el_evento_ya_ha_empezado(client):
    r = client.post("/api/v1/tickets/ticket_demo1/cancellation", json={}, headers=CLIENTE)   # Belgium, julio 2026
    assert r.status_code == 409 and "RN-C5-03" in r.json()["error"]


def test_cancelaciones_validaciones(client):
    assert client.get("/api/v1/cancellations", headers=CLIENTE).status_code == 403
    assert client.post("/api/v1/tickets/no_existe/cancellation", json={}, headers=CLIENTE).status_code == 404
    url = "/api/v1/tickets/no_existe/cancellation/resolution"
    assert client.post(url, json={"approve": True}, headers=ADMIN).status_code == 404
    assert client.post(url, json={"approve": True}, headers=CLIENTE).status_code == 403
    assert client.post("/api/v1/tickets/ticket_demo2/cancellation/resolution", json={"approve": True},
                       headers=ADMIN).status_code == 409                                    # esta active


# ------------------------------------------------------------------ Replica de eventos

def test_replica_y_fecha_historica(client):
    publicar(client, "event_fecha", "published", fecha="2027-09-01", name="Antes")
    p = nuevo_abono(client, "event_fecha")
    t = comprar(client, p["pass_id"]).json()
    publicar(client, "event_fecha", "published", fecha="2027-09-15", name="Después")
    refs = get_factory().getEventRefDAO()
    assert refs.get_event("event_fecha")["date"] == "2027-09-15" and refs.get_event("event_fecha")["name"] == "Después"
    vieja = client.get(f"/api/v1/tickets/{t['ticket_id']}", headers=CLIENTE).json()
    assert vieja["event_date"] == "2027-09-01" and vieja["event_name"] == "Antes"            # copia historica
    assert comprar(client, p["pass_id"]).json()["event_date"] == "2027-09-15"


def test_versiones_antiguas_se_descartan(client):
    client.post("/api/v1/domain-events", json=evento_c2("EventoPublicado", "event_v", "published", version=5), headers=PUBLICADOR)
    r = client.post("/api/v1/domain-events", json=evento_c2("EventoModificado", "event_v", "draft", version=4), headers=PUBLICADOR)
    assert r.status_code == 204
    assert get_factory().getEventRefDAO().get_event("event_v")["status"] == "published"
    malo = evento_c2("EventoPublicado", "event_v", "published")
    malo["type"] = "PedidoRealizado"
    assert client.post("/api/v1/domain-events", json=malo, headers=PUBLICADOR).status_code == 400
    assert client.post("/api/v1/domain-events", json=evento_c2("EventoPublicado", "event_v", "published")).status_code == 401


def test_solo_el_publicador_puede_enviar_eventos(client):
    """POST /domain-events es de uso interno (memoria 7.2): solo lo acepta el publicador. Un usuario
    con sesion no puede inyectar eventos llamando directamente al microservicio (saltandose C8)."""
    evento = evento_c2("EventoPublicado", "event_seguridad", "published")
    assert client.post("/api/v1/domain-events", json=evento).status_code == 401
    for quien in (CLIENTE, ADMIN, C2):
        assert client.post("/api/v1/domain-events", json=evento, headers=quien).status_code == 403
    assert client.post("/api/v1/domain-events", json=evento, headers=PUBLICADOR).status_code == 204
