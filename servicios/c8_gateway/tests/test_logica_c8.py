"""Pruebas de la logica de C8 Gateway con datos en memoria. httpx.MockTransport hace de C1 a C7,
como en test_comunicacion_c2.py: se comprueba a quien llama C8, con que contexto y que le devuelve al cliente."""
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi.testclient import TestClient

from c8_gateway.dao.factory import get_factory, set_factory
from c8_gateway.dao.memory import memory_store as store
from c8_gateway.impl import llamadas
from c8_gateway.impl.comun import crear_token, leer_token
from c8_gateway.impl.permisos import buscar_operacion, leer_permisos, permisos
from c8_gateway.main import app as aplicacion

PUBLICADOR = {"Authorization": f"Bearer {crear_token('publicador', 'publicador')}"}
EV02 = {"user_id": "demo_client", "old_role": "client", "new_role": "provider"}


class Red:
    """Hace de C1-C7: guarda las peticiones y responde lo que se le diga (por defecto, 204)."""

    def __init__(self):
        self.peticiones = []
        self.caidos = set()            # puertos que no responden
        self.respuestas = {}           # (puerto, metodo, ruta) -> (status, json)

    def __call__(self, peticion):
        self.peticiones.append(peticion)
        if peticion.url.port in self.caidos:
            raise httpx.ConnectError("no responde", request=peticion)
        status, cuerpo = self.respuestas.get((peticion.url.port, peticion.method, peticion.url.path), (204, None))
        return httpx.Response(status, json=cuerpo) if cuerpo is not None else httpx.Response(status)

    def a(self, puerto):
        return [p for p in self.peticiones if p.url.port == puerto]


@pytest.fixture
def red():
    store.SESIONES.clear()
    store.REVOCACIONES.clear()
    set_factory(None)
    falsa = Red()
    llamadas.set_cliente(httpx.Client(transport=httpx.MockTransport(falsa)))
    yield falsa
    llamadas.set_cliente(None)
    set_factory(None)
    store.SESIONES.clear()
    store.REVOCACIONES.clear()


@pytest.fixture
def client(red):
    aplicacion.dependency_overrides = {}
    return TestClient(aplicacion)


def entrar(rol):
    """Un cliente HTTP nuevo con la sesion demo de ese rol (cada TestClient guarda su cookie)."""
    c = TestClient(aplicacion)
    r = c.post("/api/v1/auth/demo-session", json={"role": rol})
    assert r.status_code == 200, r.text
    return c


def contexto_enviado(peticion):
    cabecera = peticion.headers.get("authorization")
    return leer_token(cabecera[7:]) if cabecera else None


def ev02(version=2, occurred_at="2026-11-05T10:00:00Z", **datos):
    return {"event_uuid": "00000000-0000-4000-8000-000000000002", "type": "RolCambiado", "version": 1,
            "occurred_at": occurred_at, "source": "C1", "aggregate_id": "demo_client", "aggregate_version": version,
            "data": {**EV02, **datos}}


# ------------------------------------------------------------------ Sesiones: demo, login y logout

@pytest.mark.parametrize("rol", ["client", "provider", "admin"])
def test_sesion_demo_crea_la_sesion_y_la_cookie(client, rol):
    r = client.post("/api/v1/auth/demo-session", json={"role": rol})
    assert r.status_code == 200 and r.json() == {"success": True, "role": rol}
    cookie = r.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie and "Max-Age=3600" in cookie
    session_id = client.cookies["session_id"]
    assert len(session_id) >= 43 and "demo" not in session_id                     # solo un token aleatorio (RN-C8-03)
    sesion = store.SESIONES[session_id]
    assert (sesion["user_id"], sesion["role"]) == (f"demo_{rol}", rol)
    assert sesion["expires_at"] - sesion["created_at"] == timedelta(hours=1)


def test_cada_inicio_de_sesion_tiene_un_session_id_nuevo_y_cierra_el_anterior(client):
    client.post("/api/v1/auth/demo-session", json={"role": "client"})
    primero = client.cookies["session_id"]
    client.post("/api/v1/auth/demo-session", json={"role": "client"})
    segundo = client.cookies["session_id"]
    assert primero != segundo and primero not in store.SESIONES and segundo in store.SESIONES


def test_sesion_demo_con_rol_no_valido_es_400(client):
    assert client.post("/api/v1/auth/demo-session", json={"role": "root"}).status_code == 400
    assert client.post("/api/v1/auth/demo-session", json={}).status_code == 400
    assert store.SESIONES == {}


def test_login_pasa_el_id_token_a_c1_y_crea_la_sesion(client, red):
    red.respuestas[(8001, "POST", "/api/v1/auth/session")] = (200, {
        "user_id": "u_real", "email": "a@b.es", "role": "provider", "expires_at": "2026-11-05T11:00:00Z", "new_user": False})
    r = client.post("/api/v1/auth/session", json={"id_token": "token-de-firebase"})
    assert r.status_code == 200 and r.json() == {"success": True, "role": "provider"}
    assert json.loads(red.a(8001)[0].content) == {"id_token": "token-de-firebase"}
    assert red.a(8001)[0].headers.get("authorization") is None                   # sin sesion todavia: como visitante
    sesion = store.SESIONES[client.cookies["session_id"]]
    assert (sesion["user_id"], sesion["role"]) == ("u_real", "provider")        # el rol lo da C1, no el cliente


def test_login_errores(client, red):
    red.respuestas[(8001, "POST", "/api/v1/auth/session")] = (401, {"success": False, "code": "UNAUTHENTICATED",
                                                                    "error": "El ID token no es válido o ha caducado."})
    r = client.post("/api/v1/auth/session", json={"id_token": "malo"})
    assert r.status_code == 401 and r.json()["code"] == "UNAUTHENTICATED"
    assert "set-cookie" not in r.headers and store.SESIONES == {}
    assert client.post("/api/v1/auth/session", json={}).status_code == 400
    red.caidos.add(8001)
    r = client.post("/api/v1/auth/session", json={"id_token": "x"})
    assert r.status_code == 503 and r.json()["code"] == "SERVICE_UNAVAILABLE" and store.SESIONES == {}


def test_logout_borra_la_sesion_y_la_cookie(client, red):
    client.post("/api/v1/auth/demo-session", json={"role": "client"})
    session_id = client.cookies["session_id"]
    r = client.delete("/api/v1/auth/session")
    assert r.status_code == 204 and session_id not in store.SESIONES
    assert "session_id=" in r.headers["set-cookie"] and "Max-Age=0" in r.headers["set-cookie"]
    assert TestClient(aplicacion).delete("/api/v1/auth/session").status_code == 204    # sin sesion tambien
    client.cookies.set("session_id", session_id)                                      # la cookie vieja ya no vale
    assert client.get("/api/v1/me").status_code == 401


def test_sesion_demo_solo_existe_en_modo_demostracion(client):
    from firestore_falso import ConectorFalso
    from c8_gateway.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
    set_factory(FirebaseDAOFactory(ConectorFalso()))
    r = client.post("/api/v1/auth/demo-session", json={"role": "admin"})
    assert r.status_code == 404 and r.json()["code"] == "NOT_FOUND" and "set-cookie" not in r.headers


# ------------------------------------------------------------------ Quien llama: 401, 403, Bearer y user_id (RN-C8-01, RN-C8-02)

def test_sin_sesion_401_y_con_otro_rol_403(client, red):
    assert client.get("/api/v1/me").status_code == 401
    assert client.get("/api/v1/admin/users").status_code == 401
    assert client.post("/api/v1/tickets", json={"pass_id": "pass1"}).status_code == 401
    cliente, proveedor, admin = entrar("client"), entrar("provider"), entrar("admin")
    assert cliente.get("/api/v1/admin/users").status_code == 403
    assert cliente.get("/api/v1/stats").status_code == 403
    assert cliente.get("/api/v1/me/rentals").status_code == 403
    assert proveedor.post("/api/v1/tickets", json={"pass_id": "pass1"}).status_code == 403
    assert proveedor.get("/api/v1/me/tickets").status_code == 403
    assert admin.post("/api/v1/tickets", json={"pass_id": "pass1"}).status_code == 403         # el admin no compra (ADR-12)
    assert admin.post("/api/v1/orders", json={"merch_id": "m", "quantity": 1}).status_code == 403
    assert admin.post("/api/v1/spaces/s1/rentals", json={}).status_code == 403                  # ni alquila
    assert proveedor.post("/api/v1/orders", json={"merch_id": "m", "quantity": 1}).status_code == 403
    assert red.peticiones == []                                                                  # nada llego a C1-C7


def test_bearer_demo_en_modo_memoria(client, red):
    red.respuestas[(8001, "GET", "/api/v1/users/me")] = (200, {"user_id": "demo_client", "role": "client"})
    r = client.get("/api/v1/me", headers={"Authorization": "Bearer demo-client"})
    assert r.status_code == 200
    ctx = contexto_enviado(red.a(8001)[0])
    assert (ctx.user_id, ctx.role) == ("demo_client", "client")
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer otro"}).status_code == 401
    assert client.get("/api/v1/admin/users", headers={"Authorization": "Bearer demo-client"}).status_code == 403
    assert client.get("/api/v1/me", headers={"Authorization": "Basic abc"}).status_code == 401


def test_el_user_id_sale_de_la_sesion_y_nunca_del_cuerpo(client, red):
    c = entrar("client")
    red.respuestas[(8005, "POST", "/api/v1/tickets")] = (201, {"ticket_id": "tk_1"})
    r = c.post("/api/v1/tickets", json={"pass_id": "pass1", "user_id": "otro_usuario"})
    assert r.status_code == 201
    peticion = red.a(8005)[0]
    assert json.loads(peticion.content) == {"pass_id": "pass1"}
    ctx = contexto_enviado(peticion)
    assert (ctx.user_id, ctx.role) == ("demo_client", "client")


def test_una_cookie_caducada_da_401_en_lo_protegido_pero_no_estropea_lo_publico(client, red):
    c = entrar("client")
    store.SESIONES[c.cookies["session_id"]]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    red.respuestas[(8002, "GET", "/api/v1/events")] = (200, [])
    assert c.get("/api/v1/me").status_code == 401
    assert c.get("/api/v1/events").status_code == 200
    assert contexto_enviado(red.a(8002)[0]) is None                                # visitante: sin Authorization
    assert store.SESIONES == {}                                                    # la caducada se borra al usarla


# ------------------------------------------------------------------ Rutas que delegan una a una (20)

RUTAS = [
    # (metodo, ruta de C8, rol, cuerpo, puerto, metodo en el otro, ruta en el otro, params)
    ("GET", "/events", None, None, 8002, "GET", "/api/v1/events", {}),
    ("GET", "/artists", None, None, 8003, "GET", "/api/v1/artists", {"limit": "100"}),
    ("GET", "/spaces", None, None, 8004, "GET", "/api/v1/spaces", {}),
    ("GET", "/spaces/space1", None, None, 8004, "GET", "/api/v1/spaces/space1", {}),
    ("GET", "/merch", None, None, 8006, "GET", "/api/v1/merch", {}),
    ("GET", "/providers", None, None, 8001, "GET", "/api/v1/providers", {}),
    ("POST", "/spaces/space1/rentals", "provider", {"comment": "Food truck"}, 8004, "POST", "/api/v1/spaces/space1/rentals", {}),
    ("POST", "/tickets", "client", {"pass_id": "pass1"}, 8005, "POST", "/api/v1/tickets", {}),
    ("POST", "/tickets/tk_1/cancellation", "client", None, 8005, "POST", "/api/v1/tickets/tk_1/cancellation", {}),
    ("POST", "/orders", "client", {"merch_id": "merch1", "quantity": 2}, 8006, "POST", "/api/v1/orders", {}),
    ("GET", "/me", "provider", None, 8001, "GET", "/api/v1/users/me", {}),
    ("PATCH", "/me", "client", {"name": "Ana", "recommendations_opt_in": True}, 8001, "PATCH", "/api/v1/users/me", {}),
    ("GET", "/me/tickets", "client", None, 8005, "GET", "/api/v1/tickets/me", {}),
    ("GET", "/me/orders", "client", None, 8006, "GET", "/api/v1/orders/me", {}),
    ("GET", "/me/rentals", "provider", None, 8004, "GET", "/api/v1/rentals/me", {}),
    ("GET", "/admin/users", "admin", None, 8001, "GET", "/api/v1/users", {}),
    ("GET", "/admin/cancellations", "admin", None, 8005, "GET", "/api/v1/cancellations", {}),
    ("POST", "/admin/cancellations/tk_1/resolution", "admin", {"approve": True, "comment": "ok"}, 8005, "POST",
     "/api/v1/tickets/tk_1/cancellation/resolution", {}),
    ("GET", "/admin/rentals", "admin", None, 8004, "GET", "/api/v1/rentals", {"status": "pending"}),
    ("POST", "/admin/rentals/rent_1/resolution", "admin", {"approve": False}, 8004, "POST",
     "/api/v1/rentals/rent_1/resolution", {}),
]


@pytest.mark.parametrize("metodo, ruta, rol, cuerpo, puerto, metodo2, ruta2, params", RUTAS,
                         ids=[f"{r[0]} {r[1]}" for r in RUTAS])
def test_ruta_delegada(client, red, metodo, ruta, rol, cuerpo, puerto, metodo2, ruta2, params):
    c = entrar(rol) if rol else client
    red.respuestas[(puerto, metodo2, ruta2)] = (200, {"hecho": ruta})
    r = c.request(metodo, f"/api/v1{ruta}", json=cuerpo)
    assert r.status_code == 200 and r.json() == {"hecho": ruta}
    [peticion] = red.a(puerto)
    assert (peticion.method, peticion.url.path) == (metodo2, ruta2)
    assert dict(peticion.url.params) == params
    assert (json.loads(peticion.content) if peticion.content else None) == cuerpo
    ctx = contexto_enviado(peticion)
    assert (ctx.user_id, ctx.role) == (f"demo_{rol}", rol) if rol else ctx is None


def test_se_devuelve_el_codigo_del_otro_microservicio_tal_cual(client, red):
    c = entrar("client")
    error = {"success": False, "code": "CONFLICT", "error": "No quedan entradas de este abono."}
    red.respuestas[(8005, "POST", "/api/v1/tickets")] = (409, error)
    r = c.post("/api/v1/tickets", json={"pass_id": "pass1"})
    assert r.status_code == 409 and r.json() == error
    red.respuestas[(8005, "POST", "/api/v1/tickets")] = (404, {**error, "code": "NOT_FOUND"})
    assert c.post("/api/v1/tickets", json={"pass_id": "nada"}).status_code == 404
    red.caidos.add(8005)
    r = c.post("/api/v1/tickets", json={"pass_id": "pass1"})
    assert r.status_code == 503 and r.json()["code"] == "SERVICE_UNAVAILABLE"


def test_los_filtros_de_la_url_viajan_a_c2_y_c4(client, red):
    client.get("/api/v1/events?name=brasil&date_from=2027-01-01&date_to=2027-12-31")
    assert dict(red.a(8002)[0].url.params) == {"name": "brasil", "date_from": "2027-01-01", "date_to": "2027-12-31"}
    client.get("/api/v1/spaces?space_type=food truck&max_size=20&location=Madrid&max_price=1000")
    assert dict(red.a(8004)[0].url.params) == {"space_type": "food truck", "max_size": "20.0", "location": "Madrid",
                                               "max_price": "1000.0"}


def test_los_publicos_van_con_la_sesion_si_la_hay(client, red):
    c = entrar("admin")
    c.get("/api/v1/events")
    c.get("/api/v1/spaces/space1")
    assert [contexto_enviado(p).role for p in red.peticiones] == ["admin", "admin"]    # el admin ve los borradores


# ------------------------------------------------------------------ Composiciones (I-04, artista, stats, status)

EVENTO = {"event_id": "event_brasil", "name": "Subsonic Brasil", "date": "2027-04-30", "status": "published",
          "artists": ["artist_lumen", "artist_echo"]}
ARTISTAS = [{"artist_id": "artist_echo", "name": "Echo Drift"}, {"artist_id": "artist_lumen", "name": "Lumen"}]
ABONOS = [{"pass_id": "pass3", "event_id": "event_brasil", "name": "Day Pass", "price": 120.0, "quota": 500, "available": 499}]


def preparar_evento(red):
    red.respuestas[(8002, "GET", "/api/v1/events/event_brasil")] = (200, EVENTO)
    red.respuestas[(8003, "GET", "/api/v1/artists")] = (200, ARTISTAS)
    red.respuestas[(8005, "GET", "/api/v1/events/event_brasil/passes")] = (200, ABONOS)


def test_detalle_de_evento_junta_c2_c3_y_c5(client, red):
    preparar_evento(red)
    r = client.get("/api/v1/events/event_brasil")
    assert r.status_code == 200
    d = r.json()
    assert d["event"]["name"] == "Subsonic Brasil" and d["event"]["status"] == "published"
    assert [a["artist_id"] for a in d["artists"]] == ["artist_echo", "artist_lumen"]
    assert d["passes"][0]["pass_id"] == "pass3" and d["passes"][0]["available"] == 499
    assert len(red.a(8003)) == 1                                                   # una sola llamada para todos los artistas
    assert dict(red.a(8003)[0].url.params)["ids"] == "artist_lumen,artist_echo"


def test_detalle_de_evento_errores(client, red):
    red.respuestas[(8002, "GET", "/api/v1/events/nada")] = (404, {"success": False, "code": "NOT_FOUND", "error": "No existe el evento."})
    assert client.get("/api/v1/events/nada").status_code == 404
    assert red.a(8003) == [] and red.a(8005) == []                                  # no se pregunta por lo demas
    preparar_evento(red)
    for puerto in (8003, 8005, 8002):
        red.caidos = {puerto}
        r = client.get("/api/v1/events/event_brasil")
        assert r.status_code == 503 and r.json()["code"] == "SERVICE_UNAVAILABLE"


def test_detalle_de_evento_sin_artistas_no_llama_a_c3(client, red):
    preparar_evento(red)
    red.respuestas[(8002, "GET", "/api/v1/events/event_brasil")] = (200, {**EVENTO, "artists": []})
    d = client.get("/api/v1/events/event_brasil").json()
    assert d["artists"] == [] and red.a(8003) == []


def test_detalle_de_artista_junta_c3_y_c7(client, red):
    red.respuestas[(8003, "GET", "/api/v1/artists/artist_lumen")] = (200, {"artist_id": "artist_lumen", "name": "Lumen", "num_songs": 2})
    red.respuestas[(8003, "GET", "/api/v1/artists/artist_lumen/songs")] = (200, [
        {"song_id": "s1", "artist_id": "artist_lumen", "title": "Uno"}])
    red.respuestas[(8007, "GET", "/api/v1/recommendations/artists/artist_lumen")] = (200, [
        {"artist_id": "artist_echo", "name": "Echo Drift", "reason": "shared_event", "score": 0.5}])
    d = client.get("/api/v1/artists/artist_lumen").json()
    assert d["artist"]["name"] == "Lumen" and d["songs"][0]["title"] == "Uno"
    assert [a["artist_id"] for a in d["recommendations"]] == ["artist_echo"]


def test_si_c7_no_responde_el_artista_sale_sin_recomendaciones(client, red):
    red.respuestas[(8003, "GET", "/api/v1/artists/artist_lumen")] = (200, {"artist_id": "artist_lumen", "name": "Lumen"})
    red.respuestas[(8003, "GET", "/api/v1/artists/artist_lumen/songs")] = (200, [])
    red.caidos.add(8007)
    r = client.get("/api/v1/artists/artist_lumen")
    assert r.status_code == 200 and r.json()["recommendations"] == [] and r.json()["songs"] == []
    red.caidos.clear()
    red.respuestas[(8007, "GET", "/api/v1/recommendations/artists/artist_lumen")] = (500, {"error": "x"})
    assert client.get("/api/v1/artists/artist_lumen").json()["recommendations"] == []


def test_detalle_de_artista_errores_de_c3(client, red):
    red.respuestas[(8003, "GET", "/api/v1/artists/nada")] = (404, {"success": False, "code": "NOT_FOUND", "error": "No existe el artista."})
    assert client.get("/api/v1/artists/nada").status_code == 404
    assert red.a(8007) == []
    red.caidos.add(8003)
    assert client.get("/api/v1/artists/artist_lumen").status_code == 503


def test_estadisticas_son_el_resumen_de_c7_solo_para_admin(client, red):
    resumen = {"total_revenue": 1.0, "tickets": {"sold": 1, "revenue": 1.0, "by_status": {}, "by_event": [], "top_passes": []},
               "spaces": {"total": 0, "by_status": {}, "occupancy": 0.0, "rental_revenue": 0.0},
               "merch": {"orders": 0, "units": 0, "revenue": 0.0, "top_products": []},
               "users": {"total": 0, "by_role": {}}}
    red.respuestas[(8007, "GET", "/api/v1/stats/summary")] = (200, resumen)
    assert client.get("/api/v1/stats").status_code == 401
    assert entrar("client").get("/api/v1/stats").status_code == 403
    r = entrar("admin").get("/api/v1/stats")
    assert r.status_code == 200 and r.json()["total_revenue"] == 1.0
    assert contexto_enviado(red.a(8007)[0]).role == "admin"


def test_status_dice_el_modo_y_si_responde_cada_microservicio(client, red):
    red.caidos = {8003, 8007}
    r = client.get("/api/v1/status")
    assert r.status_code == 200
    s = r.json()
    assert s["mode"] == "memory" and s["firebase_login"] is False and s["app"] and s["time"]
    assert s["services"] == {"c1": True, "c2": True, "c3": False, "c4": True, "c5": True, "c6": True, "c7": False}


def test_status_cumple_el_esquema_status_del_yaml(client, red):
    """`services` esta en el esquema Status de c8-gateway.yaml (c1 a c7, booleanos) y lo que devuelve
    GET /status se puede leer con el modelo generado."""
    from c8_gateway.models.status import Status
    esquema = aplicacion.openapi()["components"]["schemas"]
    servicios = esquema["Status"]["properties"]["services"]
    assert "StatusServices" in json.dumps(servicios)
    propiedades = esquema["StatusServices"]["properties"]
    assert sorted(propiedades) == [f"c{n}" for n in range(1, 8)]
    assert all("boolean" in json.dumps(v) for v in propiedades.values())
    assert "services" not in esquema["Status"]["required"]                         # campo opcional: no rompe a quien no lo lea
    red.caidos = {8005}
    estado = Status.from_dict(client.get("/api/v1/status").json())
    assert estado.services.c5 is False
    assert [getattr(estado.services, f"c{n}") for n in (1, 2, 3, 4, 6, 7)] == [True] * 6


# ------------------------------------------------------------------ POST /domain-events (EV-02 RolCambiado)

def test_solo_acepta_el_pase_del_publicador(client, red):
    assert client.post("/api/v1/domain-events", json=ev02()).status_code == 401
    assert client.post("/api/v1/domain-events", json=ev02(), headers={"Authorization": "Bearer demo-admin"}).status_code == 401
    otro = {"Authorization": f"Bearer {crear_token('u_admin', 'admin')}"}
    assert client.post("/api/v1/domain-events", json=ev02(), headers=otro).status_code == 403
    assert store.REVOCACIONES == {}


def test_rol_cambiado_borra_las_sesiones_del_usuario_y_guarda_la_revocacion(client, red):
    c1, c2, otro = entrar("client"), entrar("client"), entrar("provider")
    assert len(store.SESIONES) == 3
    r = client.post("/api/v1/domain-events", json=ev02(), headers=PUBLICADOR)
    assert r.status_code == 204
    assert [s["user_id"] for s in store.SESIONES.values()] == ["demo_provider"]       # solo queda la de otro usuario
    assert c1.get("/api/v1/me").status_code == 401 and c2.get("/api/v1/me").status_code == 401
    assert store.REVOCACIONES["demo_client"]["version"] == 2
    assert store.REVOCACIONES["demo_client"]["occurred_at"].year == 2026
    nueva = entrar("client")                                                          # volver a entrar funciona
    assert nueva.get("/api/v1/me").status_code == 204


def test_ev02_repetido_o_viejo_se_acepta_pero_no_cambia_nada(client, red):
    assert client.post("/api/v1/domain-events", json=ev02(version=3, occurred_at="2026-11-05T12:00:00Z"), headers=PUBLICADOR).status_code == 204
    assert client.post("/api/v1/domain-events", json=ev02(version=3, occurred_at="2026-11-05T12:00:00Z"), headers=PUBLICADOR).status_code == 204
    assert client.post("/api/v1/domain-events", json=ev02(version=2, occurred_at="2026-11-05T09:00:00Z"), headers=PUBLICADOR).status_code == 204
    r = store.REVOCACIONES["demo_client"]
    assert r["version"] == 3 and r["occurred_at"] == datetime(2026, 11, 5, 12, 0, tzinfo=timezone.utc)
    assert client.post("/api/v1/domain-events", json=ev02(version=4, occurred_at="2026-11-05T13:00:00Z"), headers=PUBLICADOR).status_code == 204
    assert store.REVOCACIONES["demo_client"]["version"] == 4


def test_los_bearer_emitidos_antes_del_cambio_de_rol_dan_401(client, red):
    red.respuestas[(8001, "GET", "/api/v1/users/me")] = (200, {"user_id": "demo_client"})
    demo = {"Authorization": "Bearer demo-client"}
    assert client.get("/api/v1/me", headers=demo).status_code == 200
    futuro = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    client.post("/api/v1/domain-events", json=ev02(occurred_at=futuro), headers=PUBLICADOR)
    assert client.get("/api/v1/me", headers=demo).status_code == 401                    # iat anterior al cambio (EV-02)
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer demo-provider"}).status_code == 200   # otro usuario


def test_un_bearer_emitido_despues_del_cambio_sigue_valiendo(client, red):
    red.respuestas[(8001, "GET", "/api/v1/users/me")] = (200, {"user_id": "demo_client"})
    pasado = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    client.post("/api/v1/domain-events", json=ev02(occurred_at=pasado), headers=PUBLICADOR)
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer demo-client"}).status_code == 200


def test_ev02_no_valido_es_400(client, red):
    assert client.post("/api/v1/domain-events", json={"hola": 1}, headers=PUBLICADOR).status_code == 400
    otro = {**ev02(), "type": "UsuarioRegistrado", "data": {"user_id": "u", "role": "client"}}
    assert client.post("/api/v1/domain-events", json=otro, headers=PUBLICADOR).status_code == 400
    assert store.REVOCACIONES == {}


# ------------------------------------------------------------------ Encaminamiento /api/v1/cN/...

def test_ruta_publica_va_a_c3_como_visitante_con_sus_filtros(client, red):
    red.respuestas[(8003, "GET", "/api/v1/genres")] = (200, [{"genre_id": "techno", "name": "Techno"}])
    r = client.get("/api/v1/c3/genres")
    assert r.status_code == 200 and r.json()[0]["genre_id"] == "techno"
    assert contexto_enviado(red.a(8003)[0]) is None
    client.get("/api/v1/c3/artists?genre=techno&limit=2")
    assert dict(red.a(8003)[1].url.params) == {"genre": "techno", "limit": "2"}


def test_ruta_con_x_roles_exige_sesion_y_rol(client, red):
    cuerpo = {"name": "Subsonic Lisboa", "date": "2027-09-10", "location": "Lisboa"}
    assert client.post("/api/v1/c2/events", json=cuerpo).status_code == 401
    assert entrar("client").post("/api/v1/c2/events", json=cuerpo).status_code == 403
    assert entrar("provider").post("/api/v1/c2/events", json=cuerpo).status_code == 403
    assert red.peticiones == []
    red.respuestas[(8002, "POST", "/api/v1/events")] = (201, {"event_id": "event_lisboa", "status": "draft"})
    r = entrar("admin").post("/api/v1/c2/events", json=cuerpo)
    assert r.status_code == 201 and r.json()["status"] == "draft"
    [peticion] = red.a(8002)
    assert json.loads(peticion.content) == cuerpo and contexto_enviado(peticion).role == "admin"


def test_cambio_de_rol_y_gestion_pasan_por_el_encaminamiento(client, red):
    red.respuestas[(8001, "PATCH", "/api/v1/users/u_1/role")] = (200, {"user_id": "u_1", "role": "provider"})
    r = entrar("admin").patch("/api/v1/c1/users/u_1/role", json={"role": "provider"})
    assert r.status_code == 200 and json.loads(red.a(8001)[0].content) == {"role": "provider"}
    assert entrar("client").patch("/api/v1/c1/users/u_1/role", json={"role": "admin"}).status_code == 403
    red.respuestas[(8002, "PATCH", "/api/v1/slots/slot_1")] = (409, {"success": False, "code": "CONFLICT", "error": "Solape"})
    assert entrar("admin").patch("/api/v1/c2/slots/slot_1", json={"status": "confirmed"}).status_code == 409
    red.respuestas[(8004, "GET", "/api/v1/rentals/r1")] = (200, {"rental_id": "r1"})
    assert entrar("provider").get("/api/v1/c4/rentals/r1").status_code == 200
    assert entrar("admin").get("/api/v1/c4/rentals/r1").status_code == 200
    assert entrar("client").get("/api/v1/c4/rentals/r1").status_code == 403


def test_la_plantilla_mas_concreta_gana(client, red):
    # /users/me (client, provider, admin) frente a /users/{user_id} (solo admin)
    red.respuestas[(8001, "GET", "/api/v1/users/me")] = (200, {"user_id": "demo_client"})
    assert entrar("client").get("/api/v1/c1/users/me").status_code == 200
    assert entrar("client").get("/api/v1/c1/users/otro").status_code == 403


@pytest.mark.parametrize("ruta", ["/c1/auth/verify", "/c3/domain-events", "/c4/events/e1/stages", "/c2/artists/a1/slots",
                                  "/c7/domain-events", "/c2/no-existe", "/c9/events", "/c8/status", "/c0/x", "/c1/"])
def test_lo_interno_y_lo_que_no_existe_da_404(client, red, ruta):
    c = entrar("admin")
    assert c.get(f"/api/v1{ruta}").status_code == 404
    assert c.post(f"/api/v1{ruta}", json={}).status_code in (404, 405)
    assert red.peticiones == []


def test_cuerpo_que_no_es_json_es_400_y_si_c_n_cae_503(client, red):
    c = entrar("admin")
    r = c.post("/api/v1/c2/events", content=b"esto no es json", headers={"Content-Type": "application/json"})
    assert r.status_code == 400 and r.json()["code"] == "VALIDATION_ERROR"
    red.caidos.add(8002)
    assert c.post("/api/v1/c2/events", json={"name": "x"}).status_code == 503
    assert client.get("/api/v1/c2/events").status_code == 503                          # tambien las publicas


# ------------------------------------------------------------------ Permisos leidos de los YAML

def test_leer_permisos_de_un_yaml():
    texto = ("openapi: 3.0.3\npaths:\n  /a:\n    get:\n      operationId: a\n      x-roles:\n      - admin\n      - client\n"
             "      responses: {}\n    post:\n      x-internal-subsonic: true\n  /b/{id}:\n    patch:\n      x-roles: [provider]\n"
             "    delete:\n      description: |-\n        - esto no es un rol\n  /c:\n    put:\n      x-roles:\n      - admin\ncomponents:\n"
             "  schemas:\n    x:\n      x-roles:\n      - basura\n")
    assert leer_permisos(texto) == {
        ("GET", "/a"): {"roles": ("admin", "client"), "interno": False}, ("POST", "/a"): {"roles": None, "interno": True},
        ("PATCH", "/b/{id}"): {"roles": ("provider",), "interno": False}, ("DELETE", "/b/{id}"): {"roles": None, "interno": False},
        ("PUT", "/c"): {"roles": ("admin",), "interno": False}}


def test_permisos_reales_de_los_microservicios():
    assert {c: len(permisos(c)) for c in ("c1", "c2", "c3", "c4", "c5", "c6", "c7")} == {
        "c1": 14, "c2": 10, "c3": 14, "c4": 11, "c5": 12, "c6": 10, "c7": 6}
    assert buscar_operacion("c2", "GET", "/events/e1") == {"roles": None, "interno": False}
    assert buscar_operacion("c2", "PATCH", "/events/e1")["roles"] == ("admin",)
    assert buscar_operacion("c5", "POST", "/tickets/t1/cancellation/resolution")["roles"] == ("admin",)
    assert buscar_operacion("c1", "POST", "/auth/verify")["interno"] is True
    assert buscar_operacion("c2", "DELETE", "/events/e1") is None and buscar_operacion("c9", "GET", "/x") is None
