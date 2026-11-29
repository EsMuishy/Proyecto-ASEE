"""
Pruebas de los DAO del modo microservicios (semana 3).

C8 no hace falta: httpx.MockTransport hace de C8 con respuestas con la forma
de openapi/c8-gateway.yaml. Se comprueba que los DAO piden lo que toca y que
convierten la respuesta al formato de PI (ids, fechas y géneros).

Ejecutar desde la carpeta subsonic/:
    python -m pytest -v tests/test_dao_microservicios.py
"""
import json
import os
import sys

import httpx
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from model.dao.microservicios import cliente, conversion          # noqa: E402
from model.dao.microservicios.microserviciosDAO import (             # noqa: E402
    MicroserviciosArtistDAO, MicroserviciosEventDAO, MicroserviciosMerchDAO,
    MicroserviciosPassDAO, MicroserviciosSongDAO, MicroserviciosSpaceDAO,
    MicroserviciosTicketDAO, MicroserviciosUserDAO)
from model.dao.microservicios.microserviciosDAOFactory import MicroserviciosDAOFactory  # noqa: E402

URL = "http://c8.test/api/v1"

EVENTO = {"event_id": "event_belgium", "name": "Subsonic Belgium", "date": "2026-09-01",
          "status": "published", "artists": ["artist_nova"]}
ARTISTA = {"artist_id": "artist_nova", "name": "Nova Pulse", "musicgenre": "techno"}
CANCION = {"song_id": "song1", "artist_id": "artist_nova", "title": "Subsurface",
           "musicgenre": "techno", "created_at": "2026-01-15T10:00:00Z"}
ABONO = {"pass_id": "pass1", "event_id": "event_belgium", "name": "Full Madness",
         "price": 299.0, "quota": 100, "available": 90}
ESPACIOS = [
    {"space_id": "space1", "event_id": "event_belgium", "space_type": "food truck",
     "price": 500.0, "status": "free"},
    {"space_id": "space2", "event_id": "event_belgium", "space_type": "food truck",
     "price": 400.0, "status": "rented"},
]
MERCH = [{"merch_id": "merch1", "name": "Camiseta", "price": 20.0, "stock": 5}]
TICKET = {"ticket_id": "ticket_1", "user_id": "demo_client", "event_id": "event_belgium",
          "pass_id": "pass1", "event_name": "Subsonic Belgium", "pass_name": "Full Madness",
          "price": 299.0, "purchase_date": "2026-09-01T16:30:00Z", "status": "active",
          "event_date": "2026-09-01"}
PEDIDO = {"order_id": "order_1", "user_id": "demo_client", "merch_id": "merch1",
          "merch_name": "Camiseta", "price": 20.0, "quantity": 2, "total": 40.0,
          "purchase_date": "2026-09-01T16:30:00Z"}
ALQUILERES = [
    {"rental_id": "rental_1", "space_id": "space1", "provider_id": "demo_provider",
     "status": "pending", "requested_at": "2026-09-01T16:30:00Z", "space": ESPACIOS[0]},
    {"rental_id": "rental_2", "space_id": "space2", "provider_id": "demo_provider",
     "status": "approved", "requested_at": "2026-09-01T16:30:00Z", "space": ESPACIOS[1]},
    {"rental_id": "rental_3", "space_id": "space1", "provider_id": "demo_provider",
     "status": "rejected", "requested_at": "2026-08-01T16:30:00Z", "space": ESPACIOS[0]},
]
ESTADISTICAS = {
    "tickets": {"sold": 1, "revenue": 299.0, "by_status": {"active": 1},
                "by_event": [{"event": "Subsonic Belgium", "count": 1, "revenue": 299.0}],
                "top_passes": [{"pass": "Full Madness (Subsonic Belgium)", "count": 1}]},
    "spaces": {"total": 2, "by_status": {"free": 1, "requested": 0, "rented": 1},
               "occupancy": 50.0, "rental_revenue": 400.0},
    "merch": {"orders": 1, "units": 2, "revenue": 40.0,
              "top_products": [{"name": "Camiseta", "units": 2}]},
    "users": {"total": 3, "by_role": {"client": 1, "provider": 1, "admin": 1}},
    "total_revenue": 739.0,
}
YO = {"user_id": "demo_client", "email": "client@subsonic.test", "name": "Client Demo",
      "role": "client"}


class FalsoC8:
    """Hace de C8 y apunta cada petición que recibe."""

    def __init__(self, generos=True):
        self.peticiones = []
        self.generos = generos

    def __call__(self, request):
        self.peticiones.append(request)
        ruta = request.url.path.removeprefix("/api/v1")
        m = request.method
        if m == "POST" and ruta in ("/auth/session", "/auth/demo-session"):
            self.rol = (json.loads(request.content).get("role") if ruta == "/auth/demo-session"
                        else "client")
            return httpx.Response(200, json={"success": True, "role": self.rol},
                                  headers={"Set-Cookie": "session_id=galleta-c8; HttpOnly; Path=/"})
        if m == "DELETE" and ruta == "/auth/session":
            return httpx.Response(204)
        if ruta == "/me":
            if "session_id=galleta-c8" not in request.headers.get("cookie", ""):
                return httpx.Response(401, json={"success": False, "code": "UNAUTHENTICATED"})
            if m == "PATCH":
                return httpx.Response(200, json={**YO, **json.loads(request.content)})
            rol = getattr(self, "rol", "client")
            return httpx.Response(200, json={**YO, "user_id": f"demo_{rol}", "role": rol})
        # ---- escrituras y administración (fase 6)
        if m == "POST" and ruta == "/tickets":
            return httpx.Response(201, json={**TICKET, "ticket_id": "ticket_nuevo"})
        if m == "POST" and ruta == "/tickets/ticket_1/cancellation":
            return httpx.Response(200, json={**TICKET, "status": "cancellation_requested"})
        if m == "POST" and ruta == "/tickets/ticket_9/cancellation":
            return httpx.Response(409, json={"success": False, "code": "CONFLICT",
                                             "error": "El evento ya ha empezado (RN-C5-03)."})
        if ruta == "/admin/cancellations":
            return httpx.Response(200, json=[{**TICKET, "status": "cancellation_requested"}])
        if m == "POST" and ruta == "/admin/cancellations/ticket_1/resolution":
            return httpx.Response(200, json={**TICKET, "status": "cancelled"})
        if m == "POST" and ruta == "/orders":
            return httpx.Response(201, json={**PEDIDO, "order_id": "order_nuevo"})
        if m == "POST" and ruta == "/spaces/space1/rentals":
            return httpx.Response(201, json=ALQUILERES[0])
        if m == "POST" and ruta == "/spaces/space2/rentals":
            return httpx.Response(409, json={"success": False, "code": "CONFLICT"})
        if ruta == "/admin/rentals":
            return httpx.Response(200, json=[ALQUILERES[0]])
        if m == "POST" and ruta == "/admin/rentals/rental_1/resolution":
            return httpx.Response(200, json={**ALQUILERES[0], "status": "approved"})
        if ruta == "/admin/users":
            return httpx.Response(200, json=[{**YO, "service_type": None}])
        if ruta == "/stats":
            return httpx.Response(200, json=ESTADISTICAS)
        if ruta == "/c3/genres":
            if not self.generos:          # el encaminamiento de C8 aún no está
                return httpx.Response(500, json={"success": False})
            return httpx.Response(200, json=[{"genre_id": "techno", "description": "Techno"}])
        if ruta == "/events":
            return httpx.Response(200, json=[EVENTO])
        if ruta == "/events/event_belgium":
            return httpx.Response(200, json={"event": EVENTO, "artists": [ARTISTA],
                                             "passes": [ABONO]})
        if ruta == "/artists":
            return httpx.Response(200, json=[ARTISTA])
        if ruta == "/artists/artist_nova":
            return httpx.Response(200, json={"artist": ARTISTA, "songs": [CANCION],
                                             "recommendations": []})
        if ruta == "/spaces":
            return httpx.Response(200, json=ESPACIOS)
        if ruta == "/spaces/space1":
            return httpx.Response(200, json=ESPACIOS[0])
        if ruta == "/merch":
            return httpx.Response(200, json=MERCH)
        if ruta == "/providers":
            return httpx.Response(200, json=[{"name": "Tacos Paco", "service_type": "comida"}])
        if ruta == "/me/tickets":
            return httpx.Response(200, json=[TICKET])
        if ruta == "/me/orders":
            return httpx.Response(200, json=[PEDIDO])
        if ruta == "/me/rentals":
            return httpx.Response(200, json=ALQUILERES)
        if ruta == "/c5/passes/pass1":
            return httpx.Response(200, json=ABONO)
        if ruta == "/servicio-caido":
            raise httpx.ConnectError("C8 no responde")
        return httpx.Response(404, json={"success": False, "code": "NOT_FOUND"})


@pytest.fixture
def c8():
    falso = FalsoC8()
    cliente.set_cliente(httpx.Client(base_url=URL, transport=httpx.MockTransport(falso)))
    conversion.olvidar_generos()
    yield falso
    conversion.olvidar_generos()


# ------------------------------------------------------------------ fábrica
def test_la_fabrica_crea_todos_los_dao():
    f = MicroserviciosDAOFactory()
    for metodo in ("getUserDao", "getSongsDAO", "getMusicgenreDAO", "getArtistDAO",
                   "getEventDAO", "getPassDAO", "getTicketDAO", "getSpaceDAO", "getMerchDAO"):
        assert getattr(f, metodo)() is not None


# ------------------------------------------------------------------ conversiones
def test_fecha_iso_con_zona_pasa_al_formato_de_pi():
    salida = conversion.fecha("2026-09-01T16:30:00+00:00")
    assert len(salida) == 19 and salida[4] == "-" and salida[10] == " "


def test_fecha_que_no_se_entiende_se_deja_igual():
    assert conversion.fecha("mañana") == "mañana"
    assert conversion.fecha("2026-09-01") == "2026-09-01"


# ------------------------------------------------------------------ lecturas
def test_eventos_con_id(c8):
    eventos = json.loads(MicroserviciosEventDAO().get_events())
    assert eventos[0]["id"] == "event_belgium"


def test_busqueda_de_eventos_manda_los_filtros(c8):
    MicroserviciosEventDAO().search_events("bel", "2026-01-01", None)
    params = c8.peticiones[-1].url.params
    assert params["name"] == "bel" and params["date_from"] == "2026-01-01"
    assert "date_to" not in params


def test_evento_que_no_existe_da_diccionario_vacio(c8):
    assert json.loads(MicroserviciosEventDAO().get_event("no_existe")) == {}


def test_artistas_con_id_y_nombre_del_genero(c8):
    artista = json.loads(MicroserviciosArtistDAO().get_artists())[0]
    assert artista["id"] == "artist_nova" and artista["musicgenre"] == "Techno"


def test_genero_sin_encaminamiento_sale_con_mayuscula(c8):
    c8.generos = False
    artista = json.loads(MicroserviciosArtistDAO().get_artist("artist_nova"))
    assert artista["musicgenre"] == "Techno"


def test_canciones_de_un_artista(c8):
    cancion = json.loads(MicroserviciosSongDAO().get_songs_by_artist("artist_nova"))[0]
    assert cancion["id"] == "song1" and cancion["musicgenre"] == "Techno"
    assert "T" not in cancion["created_at"]


def test_artistas_y_abonos_de_un_evento(c8):
    assert json.loads(MicroserviciosArtistDAO().get_artists_by_event("event_belgium"))[0]["id"] \
        == "artist_nova"
    abono = json.loads(MicroserviciosPassDAO().get_passes_by_event("event_belgium"))[0]
    assert abono["id"] == "pass1" and abono["price"] == 299.0
    assert json.loads(MicroserviciosPassDAO().get_pass("pass1"))["id"] == "pass1"


def test_busqueda_de_espacios_solo_libres_y_con_filtros(c8):
    libres = json.loads(MicroserviciosSpaceDAO().search_spaces("food truck", None, None, 600))
    assert [s["id"] for s in libres] == ["space1"]
    params = c8.peticiones[-1].url.params
    assert params["space_type"] == "food truck" and params["max_price"] == "600"
    assert "max_size" not in params


def test_merch_y_un_producto(c8):
    assert json.loads(MicroserviciosMerchDAO().get_merch())[0]["id"] == "merch1"
    assert json.loads(MicroserviciosMerchDAO().get_merch_item("merch1"))["name"] == "Camiseta"
    assert json.loads(MicroserviciosMerchDAO().get_merch_item("nada")) == {}


def test_mis_entradas_y_mis_pedidos(c8):
    entrada = json.loads(MicroserviciosTicketDAO().get_tickets_by_user("demo_client"))[0]
    assert entrada["id"] == "ticket_1" and "T" not in entrada["purchase_date"]
    pedido = json.loads(MicroserviciosMerchDAO().get_orders_by_user("demo_client"))[0]
    assert pedido["id"] == "order_1" and pedido["quantity"] == 2


def test_mis_alquileres_salen_como_espacios(c8):
    espacios = json.loads(MicroserviciosSpaceDAO().get_spaces_by_provider("demo_provider"))
    assert [(e["id"], e["status"]) for e in espacios] == [("space1", "requested"),
                                                         ("space2", "rented")]


def test_proveedores(c8):
    assert json.loads(MicroserviciosUserDAO().get_providers())[0]["name"] == "Tacos Paco"


def test_c8_caido_no_rompe_la_web():
    def caido(request):
        raise httpx.ConnectError("C8 no responde")
    cliente.set_cliente(httpx.Client(base_url=URL, transport=httpx.MockTransport(caido)))
    assert json.loads(MicroserviciosEventDAO().get_events()) == []
    assert json.loads(MicroserviciosSpaceDAO().get_space("space1")) == {}


# ------------------------------------------------------------------ sesión
def test_login_devuelve_la_sesion_con_la_cookie_de_c8(c8):
    user = json.loads(MicroserviciosUserDAO().checking_user("token-de-firebase"))
    assert user["id"] == "demo_client"
    assert user["session"]["role"] == "client"
    assert user["session"]["c8_session_id"] == "galleta-c8"
    assert json.loads(c8.peticiones[0].content) == {"id_token": "token-de-firebase"}


def test_login_demo(c8):
    sesion = MicroserviciosUserDAO().demo_login("client")
    assert sesion["id_user"] == "demo_client" and sesion["c8_session_id"] == "galleta-c8"
    assert json.loads(c8.peticiones[0].content) == {"role": "client"}


def test_las_peticiones_llevan_la_cookie_del_contextvar(c8):
    token = cliente.sesion_c8.set("galleta-c8")
    try:
        assert json.loads(MicroserviciosUserDAO().get_user("demo_client"))["id"] == "demo_client"
    finally:
        cliente.sesion_c8.reset(token)
    # Sin sesión no se manda cookie y C8 responde 401: no hay usuario.
    assert json.loads(MicroserviciosUserDAO().get_user("demo_client")) == {}


def test_el_cliente_no_guarda_cookies_entre_usuarios(c8):
    MicroserviciosUserDAO().checking_user("token")        # C8 devuelve Set-Cookie
    MicroserviciosEventDAO().get_events()                  # otra petición, sin sesión
    assert "cookie" not in c8.peticiones[-1].headers


def test_cerrar_sesion_avisa_a_c8(c8):
    from fastapi import Response
    from controller import session as ses

    class Peticion:
        cookies = {"session_id": "sesion-pi"}

    ses.sessions["sesion-pi"] = {"id_user": "demo_client", "c8_session_id": "galleta-c8"}
    ses.destroy_session(Peticion(), Response())
    ultima = c8.peticiones[-1]
    assert ultima.method == "DELETE" and ultima.url.path.endswith("/auth/session")
    assert "session_id=galleta-c8" in ultima.headers["cookie"]
    assert "sesion-pi" not in ses.sessions


# ------------------------------------------------------------------ escrituras (fase 6)
def _cuerpo(peticion):
    return json.loads(peticion.content) if peticion.content else None


def test_comprar_entrada_solo_manda_el_abono(c8):
    from model.dto.ticketDTO import TicketDTO
    dto = TicketDTO()
    dto.set_user_id("otro_usuario")          # C8 lo ignora: el usuario sale de la sesión
    dto.set_pass_id("pass1")
    dto.set_price(1.0)
    assert MicroserviciosTicketDAO().create_ticket(dto) == "ticket_nuevo"
    assert _cuerpo(c8.peticiones[-1]) == {"pass_id": "pass1"}


def test_una_entrada_suelta_sale_de_mis_entradas(c8):
    assert json.loads(MicroserviciosTicketDAO().get_ticket("ticket_1"))["pass_id"] == "pass1"
    assert json.loads(MicroserviciosTicketDAO().get_ticket("no_existe")) == {}


def test_pedir_cancelacion(c8):
    assert MicroserviciosTicketDAO().request_cancellation("ticket_1", "demo_client") is True
    assert MicroserviciosTicketDAO().request_cancellation("ticket_9", "demo_client") is False


def test_admin_ve_y_resuelve_cancelaciones(c8):
    pendientes = json.loads(MicroserviciosTicketDAO().get_cancellation_requests())
    assert pendientes[0]["id"] == "ticket_1" and "T" not in pendientes[0]["purchase_date"]
    assert MicroserviciosTicketDAO().resolve_cancellation("ticket_1", True) is True
    assert _cuerpo(c8.peticiones[-1]) == {"approve": True}


def test_comprar_merch(c8):
    from model.dto.merchOrderDTO import MerchOrderDTO
    dto = MerchOrderDTO()
    dto.set_merch_id("merch1")
    dto.set_quantity(2)
    dto.set_price(999.0)                     # el precio lo pone C6, no la web
    assert MicroserviciosMerchDAO().buy_merch(dto) == "order_nuevo"
    assert _cuerpo(c8.peticiones[-1]) == {"merch_id": "merch1", "quantity": 2}


def test_pedir_alquiler_y_espacio_ocupado(c8):
    assert MicroserviciosSpaceDAO().request_rental("space1", "demo_provider") is True
    assert MicroserviciosSpaceDAO().request_rental("space2", "demo_provider") is False


def test_admin_ve_las_solicitudes_como_espacios(c8):
    solicitudes = json.loads(MicroserviciosSpaceDAO().get_rental_requests())
    assert [(s["id"], s["status"]) for s in solicitudes] == [("space1", "requested")]


def test_resolver_alquiler_usa_la_solicitud_y_no_el_espacio(c8):
    assert MicroserviciosSpaceDAO().resolve_rental("space1", True) is True
    ultima = c8.peticiones[-1]
    assert ultima.url.path.endswith("/admin/rentals/rental_1/resolution")
    assert _cuerpo(ultima) == {"approve": True}
    # Un espacio sin solicitud pendiente no se puede resolver.
    assert MicroserviciosSpaceDAO().resolve_rental("space2", True) is False


def test_actualizar_perfil_solo_manda_campos_permitidos(c8):
    token = cliente.sesion_c8.set("galleta-c8")
    try:
        ok = MicroserviciosUserDAO().update_user("demo_client",
                                                 {"name": "Nuevo", "role": "admin"})
    finally:
        cliente.sesion_c8.reset(token)
    assert ok is True
    assert _cuerpo(c8.peticiones[-1]) == {"name": "Nuevo"}


def test_admin_ve_los_usuarios(c8):
    usuario = json.loads(MicroserviciosUserDAO().get_all_users())[0]
    assert usuario["id"] == "demo_client" and usuario["service_type"] == ""


class _ModelFalso:
    """Lo justo del Model para llamar a get_statistics sin crear los DAO."""
    mode = "microservicios"


def test_estadisticas_salen_de_get_stats(c8):
    from model.model import Model
    stats = json.loads(Model.get_statistics(_ModelFalso()))
    assert stats == ESTADISTICAS


def test_estadisticas_a_cero_si_c8_no_responde():
    from model.model import Model

    def caido(request):
        raise httpx.ConnectError("C8 no responde")
    cliente.set_cliente(httpx.Client(base_url=URL, transport=httpx.MockTransport(caido)))
    stats = json.loads(Model.get_statistics(_ModelFalso()))
    assert stats["total_revenue"] == 0 and stats["tickets"]["sold"] == 0


# ------------------------------------------------------------------ errores de C8
def test_se_guarda_el_ultimo_error_de_c8(c8):
    assert MicroserviciosTicketDAO().request_cancellation("ticket_9", "demo_client") is False
    assert cliente.ultimo_error() == (409, "El evento ya ha empezado (RN-C5-03).")
    # Una llamada que va bien lo borra.
    MicroserviciosEventDAO().get_events()
    assert cliente.ultimo_error() is None


def test_c8_caido_deja_un_503():
    def caido(request):
        raise httpx.ConnectError("C8 no responde")
    cliente.set_cliente(httpx.Client(base_url=URL, transport=httpx.MockTransport(caido)))
    MicroserviciosSpaceDAO().request_rental("space1", "demo_provider")
    assert cliente.ultimo_error()[0] == 503
