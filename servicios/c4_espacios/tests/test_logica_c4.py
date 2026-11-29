"""Pruebas de la logica de negocio de C4 con los datos de prueba en memoria."""
import itertools

from c4_espacios.dao.factory import get_factory
from c4_espacios.impl.comun import crear_token


def como(user_id, role):
    return {"Authorization": f"Bearer {crear_token(user_id, role)}"}


ADMIN = como("u_admin", "admin")
PROV = como("prov_a", "provider")
PROV2 = como("prov_b", "provider")
CLIENTE = como("u_cliente", "client")
C2 = como("c2", "service")
PUBLICADOR = como("publicador", "publicador")

_versiones = itertools.count(100)


def evento_c2(tipo, event_id, status, version=None, name="Evento de prueba", location="Recinto"):
    data = {"event_id": event_id, "name": name, "date": "2027-08-01", "end_date": "2027-08-02", "status": status}
    if tipo != "EventoCreado":
        data["location"] = location
    return {"event_uuid": f"{event_id}-{tipo}-{status}", "type": tipo, "version": 1,
            "occurred_at": "2026-10-20T10:00:00Z", "source": "C2", "aggregate_id": event_id,
            "aggregate_version": version or next(_versiones), "data": data}


def nuevo_evento(client, event_id, status="published"):
    tipo = {"draft": "EventoCreado", "published": "EventoPublicado"}.get(status, "EventoModificado")
    assert client.post("/api/v1/domain-events", json=evento_c2(tipo, event_id, status), headers=PUBLICADOR).status_code == 204


def nuevo_espacio(client, event_id="event_brasil", space_type="food truck", **extra):
    cuerpo = {"event_id": event_id, "space_type": space_type, "location": "Zona Sur", "size": 20,
              "price": 500.0, **extra}
    r = client.post("/api/v1/spaces", json=cuerpo, headers=ADMIN)
    assert r.status_code == 201, r.json()
    return r.json()


def solicitar(client, space_id, quien=PROV, comentario=None):
    cuerpo = {"comment": comentario} if comentario else {}
    return client.post(f"/api/v1/spaces/{space_id}/rentals", json=cuerpo, headers=quien)


def eventos():
    return get_factory().getOutboxDAO().get_events()


# ------------------------------------------------------------------ Visibilidad (RN-C4-06)

def test_publico_no_ve_borradores(client):
    publico = [s["space_id"] for s in client.get("/api/v1/spaces").json()]
    assert "stage_madrid_main" not in publico and "space1" in publico      # finished si se ve
    admin = [s["space_id"] for s in client.get("/api/v1/spaces", headers=ADMIN).json()]
    assert "stage_madrid_main" in admin
    assert client.get("/api/v1/spaces/stage_madrid_main").status_code == 404
    assert client.get("/api/v1/spaces/stage_madrid_main", headers=PROV).status_code == 404
    assert client.get("/api/v1/spaces/stage_madrid_main", headers=ADMIN).status_code == 200


def test_filtros(client):
    def ids(query):
        return {s["space_id"] for s in client.get(f"/api/v1/spaces?{query}").json()}
    assert ids("event_id=event_belgium") == {"space1", "space2"}
    assert ids("space_type=bebida") >= {"space3"}
    assert "space2" not in ids("max_price=1000&event_id=event_belgium")
    assert ids("location=norte") >= {"space1"}
    assert "space1" not in ids("max_size=17&event_id=event_belgium")
    assert ids("status=requested") >= {"space3"}
    assert client.get("/api/v1/spaces?space_type=parking").status_code == 400
    assert len(client.get("/api/v1/spaces?limit=2").json()) == 2


def test_ver_espacio_y_404(client):
    assert client.get("/api/v1/spaces/space1").json()["event_name"] == "Subsonic Belgium"
    r = client.get("/api/v1/spaces/no_existe")
    assert r.status_code == 404 and r.json()["code"] == "NOT_FOUND"


# ------------------------------------------------------------------ Crear y modificar

def test_crear_espacio_solo_admin_y_ev18(client):
    cuerpo = {"event_id": "event_brasil", "space_type": "vip", "location": "Grada", "price": 300.0}
    assert client.post("/api/v1/spaces", json=cuerpo).status_code == 401
    assert client.post("/api/v1/spaces", json=cuerpo, headers=PROV).status_code == 403
    antes = len(eventos())
    r = client.post("/api/v1/spaces", json=cuerpo, headers=ADMIN)
    assert r.status_code == 201
    space = r.json()
    assert space["status"] == "free" and space["event_name"] == "Subsonic Brasil" and space["rented_by"] is None
    [ev] = eventos()[antes:]
    assert ev["type"] == "EspacioActualizado" and ev["aggregate_version"] == 1
    assert ev["data"] == {"space_id": space["space_id"], "event_id": "event_brasil", "space_type": "vip",
                          "rentable": True, "price": 300.0}


def test_crear_espacio_segun_estado_del_evento(client):
    # En borrador si se puede preparar el recinto (ADR-16); un escenario no es alquilable.
    antes = len(eventos())
    escenario = nuevo_espacio(client, "event_madrid", "escenario")
    assert eventos()[antes]["data"]["rentable"] is False
    assert escenario["status"] == "free"
    cuerpo = {"space_type": "bebida", "location": "Zona", "price": 1.0}
    assert client.post("/api/v1/spaces", json={**cuerpo, "event_id": "event_belgium"}, headers=ADMIN).status_code == 409
    r = client.post("/api/v1/spaces", json={**cuerpo, "event_id": "event_no_llegado"}, headers=ADMIN)
    assert r.status_code == 409 and "event_refs" in r.json()["error"]


def test_crear_espacio_validaciones(client):
    base = {"event_id": "event_brasil", "space_type": "bebida", "location": "Zona", "price": 10.0}
    assert client.post("/api/v1/spaces", json={**base, "price": -1}, headers=ADMIN).status_code == 400
    assert client.post("/api/v1/spaces", json={**base, "space_type": "parking"}, headers=ADMIN).status_code == 400
    assert client.post("/api/v1/spaces", json={**base, "location": " "}, headers=ADMIN).status_code == 400
    sin_ubicacion = {k: v for k, v in base.items() if k != "location"}
    assert client.post("/api/v1/spaces", json=sin_ubicacion, headers=ADMIN).status_code == 400


def test_modificar_espacio(client):
    s = nuevo_espacio(client)
    antes = len(eventos())
    r = client.patch(f"/api/v1/spaces/{s['space_id']}", json={"price": 650.0, "capacity": 40}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["price"] == 650.0 and r.json()["capacity"] == 40
    [ev] = eventos()[antes:]
    assert ev["type"] == "EspacioActualizado" and ev["aggregate_version"] == 2
    assert client.patch(f"/api/v1/spaces/{s['space_id']}", json={}, headers=ADMIN).status_code == 400
    assert client.patch(f"/api/v1/spaces/{s['space_id']}", json={"price": None}, headers=ADMIN).status_code == 400
    assert client.patch(f"/api/v1/spaces/{s['space_id']}", json={"price": 1}, headers=PROV).status_code == 403
    assert client.patch("/api/v1/spaces/no_existe", json={"price": 1}, headers=ADMIN).status_code == 404
    # Evento finalizado: solo lectura
    assert client.patch("/api/v1/spaces/space1", json={"price": 1}, headers=ADMIN).status_code == 409


# ------------------------------------------------------------------ Alquileres

def test_solicitar_alquiler(client):
    s = nuevo_espacio(client)
    antes = len(eventos())
    r = solicitar(client, s["space_id"], comentario="Food truck de arepas")
    assert r.status_code == 201
    rental = r.json()
    assert rental["status"] == "pending" and rental["provider_id"] == "prov_a"
    assert rental["provider_comment"] == "Food truck de arepas" and rental["resolved_at"] is None
    espacio = client.get(f"/api/v1/spaces/{s['space_id']}").json()
    assert espacio["status"] == "requested" and espacio["rented_by"] == "prov_a"
    [ev] = eventos()[antes:]
    assert ev["type"] == "AlquilerSolicitado" and ev["aggregate_id"] == rental["rental_id"]
    assert ev["data"] == {"rental_id": rental["rental_id"], "space_id": s["space_id"], "provider_id": "prov_a"}


def test_solicitar_sin_cuerpo(client):
    s = nuevo_espacio(client)
    r = client.post(f"/api/v1/spaces/{s['space_id']}/rentals", headers=PROV)
    assert r.status_code == 201 and r.json()["provider_comment"] is None


def test_reglas_de_la_solicitud(client):
    s = nuevo_espacio(client)
    assert solicitar(client, s["space_id"], quien=CLIENTE).status_code == 403            # RN-C4-02
    assert solicitar(client, s["space_id"], quien=ADMIN).status_code == 403
    assert solicitar(client, s["space_id"], comentario="x" * 501).status_code == 400
    assert solicitar(client, s["space_id"]).status_code == 201
    r = solicitar(client, s["space_id"], quien=PROV2)                                     # RN-C4-01
    assert r.status_code == 409 and "RN-C4-01" in r.json()["error"]
    assert "RN-C4-03" in solicitar(client, "stage_brasil_main").json()["error"]           # escenario
    assert solicitar(client, "space1").status_code == 409                                  # evento finished
    assert solicitar(client, "no_existe").status_code == 404


def test_no_se_solicita_en_borrador(client):
    nuevo_evento(client, "event_borrador", "draft")
    s = nuevo_espacio(client, "event_borrador")
    r = solicitar(client, s["space_id"])
    assert r.status_code == 409 and "RN-C4-06" in r.json()["error"]
    nuevo_evento(client, "event_borrador", "published")
    assert solicitar(client, s["space_id"]).status_code == 201


def test_aprobar(client):
    s = nuevo_espacio(client, price=720.0)
    rental = solicitar(client, s["space_id"]).json()
    url = f"/api/v1/rentals/{rental['rental_id']}/resolution"
    assert client.post(url, json={"approve": True}, headers=PROV).status_code == 403
    antes = len(eventos())
    r = client.post(url, json={"approve": True, "comment": "Bienvenidos"}, headers=ADMIN)
    assert r.status_code == 200
    detalle = r.json()
    assert detalle["status"] == "approved" and detalle["resolved_by"] == "u_admin"
    assert detalle["comment"] == "Bienvenidos" and detalle["resolved_at"] is not None
    assert detalle["space"]["status"] == "rented" and detalle["space"]["rented_by"] == "prov_a"
    [ev] = eventos()[antes:]
    assert ev["type"] == "EspacioAlquilado" and ev["aggregate_version"] == 2
    assert ev["data"] == {"rental_id": rental["rental_id"], "space_id": s["space_id"], "event_id": "event_brasil",
                          "provider_id": "prov_a", "price": 720.0}
    r = client.post(url, json={"approve": False}, headers=ADMIN)
    assert r.status_code == 409


def test_rechazar_libera_el_espacio(client):
    s = nuevo_espacio(client)
    rental = solicitar(client, s["space_id"]).json()
    antes = len(eventos())
    r = client.post(f"/api/v1/rentals/{rental['rental_id']}/resolution", json={"approve": False}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["status"] == "rejected"
    assert r.json()["space"]["status"] == "free" and r.json()["space"]["rented_by"] is None   # RN-C4-04
    [ev] = eventos()[antes:]
    assert ev["type"] == "AlquilerRechazado" and ev["data"] == {"rental_id": rental["rental_id"],
                                                                "space_id": s["space_id"]}
    assert solicitar(client, s["space_id"], quien=PROV2).status_code == 201                 # vuelve a estar libre


def test_resolver_validaciones(client):
    assert client.post("/api/v1/rentals/no_existe/resolution", json={"approve": True}, headers=ADMIN).status_code == 404
    assert client.post("/api/v1/rentals/rental_demo1/resolution", json={}, headers=ADMIN).status_code == 400


def test_consultar_solicitudes(client):
    s = nuevo_espacio(client)
    mia = solicitar(client, s["space_id"]).json()
    # Mis solicitudes: solo las del proveedor, con el espacio incluido
    mias = client.get("/api/v1/rentals/me", headers=PROV).json()
    assert all(r["provider_id"] == "prov_a" for r in mias)
    assert mias[0]["rental_id"] == mia["rental_id"] and mias[0]["space"]["space_id"] == s["space_id"]
    assert client.get("/api/v1/rentals/me", headers=ADMIN).status_code == 403
    # Una solicitud: el proveedor que la hizo o un admin
    url = f"/api/v1/rentals/{mia['rental_id']}"
    assert client.get(url, headers=PROV).status_code == 200
    assert client.get(url, headers=ADMIN).json()["space"]["status"] == "requested"
    assert client.get(url, headers=PROV2).status_code == 403
    assert client.get(url, headers=CLIENTE).status_code == 403
    assert client.get("/api/v1/rentals/no_existe", headers=ADMIN).status_code == 404
    # Todas (admin), con filtros
    assert client.get("/api/v1/rentals", headers=PROV).status_code == 403
    pendientes = client.get("/api/v1/rentals?status=pending&limit=100", headers=ADMIN).json()
    assert {"rental_demo1", mia["rental_id"]} <= {r["rental_id"] for r in pendientes}
    assert all(r["status"] == "pending" for r in pendientes)
    de_brasil = client.get("/api/v1/rentals?event_id=event_brasil&limit=100", headers=ADMIN).json()
    assert all(r["space"]["event_id"] == "event_brasil" for r in de_brasil)


# ------------------------------------------------------------------ Interno

def test_escenarios_para_c2(client):
    r = client.get("/api/v1/events/event_madrid/stages", headers=C2)        # tambien en borrador
    assert r.status_code == 200 and "stage_madrid_main" in [s["space_id"] for s in r.json()]
    assert all(s["space_type"] == "escenario" and s["event_id"] == "event_madrid" for s in r.json())
    assert client.get("/api/v1/events/event_sin_nada/stages", headers=C2).json() == []
    assert client.get("/api/v1/events/event_madrid/stages").status_code == 401


def test_replica_de_eventos_y_versiones(client):
    refs = get_factory().getEventRefDAO()
    assert client.post("/api/v1/domain-events", json=evento_c2("EventoCreado", "event_rep", "draft", 1),
                       headers=PUBLICADOR).status_code == 204
    assert refs.get_event("event_rep")["status"] == "draft"
    client.post("/api/v1/domain-events", json=evento_c2("EventoPublicado", "event_rep", "published", 3), headers=PUBLICADOR)
    # Llega tarde un mensaje antiguo (version 2): se descarta, pero se responde 204 (ADR-17)
    r = client.post("/api/v1/domain-events", json=evento_c2("EventoModificado", "event_rep", "draft", 2), headers=PUBLICADOR)
    assert r.status_code == 204
    assert refs.get_event("event_rep")["status"] == "published" and refs.get_event("event_rep")["version"] == 3
    assert refs.get_event("event_rep")["location"] == "Recinto"


def test_cambio_de_nombre_actualiza_event_name(client):
    nuevo_evento(client, "event_nombre", "published")
    s = nuevo_espacio(client, "event_nombre")
    client.post("/api/v1/domain-events",
                json=evento_c2("EventoModificado", "event_nombre", "published", name="Subsonic Lisboa"), headers=PUBLICADOR)
    assert client.get(f"/api/v1/spaces/{s['space_id']}").json()["event_name"] == "Subsonic Lisboa"


def test_evento_que_no_consume_da_400(client):
    malo = evento_c2("EventoPublicado", "event_x", "published")
    malo["type"] = "SlotProgramado"
    assert client.post("/api/v1/domain-events", json=malo, headers=PUBLICADOR).status_code == 400
    assert client.post("/api/v1/domain-events", json=evento_c2("EventoPublicado", "event_x", "published")).status_code == 401


def test_solo_el_publicador_puede_enviar_eventos(client):
    """POST /domain-events es de uso interno (memoria 7.2): solo lo acepta el publicador. Un usuario
    con sesion no puede inyectar eventos llamando directamente al microservicio (saltandose C8)."""
    evento = evento_c2("EventoPublicado", "event_seguridad", "published")
    assert client.post("/api/v1/domain-events", json=evento).status_code == 401
    for quien in (CLIENTE, ADMIN, C2):
        assert client.post("/api/v1/domain-events", json=evento, headers=quien).status_code == 403
    assert client.post("/api/v1/domain-events", json=evento, headers=PUBLICADOR).status_code == 204
