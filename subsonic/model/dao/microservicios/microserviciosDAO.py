"""
Implementaciones de los DAO para el modo microservicios.

Cada metodo llama a C8 (API Gateway) y convierte la respuesta al MISMO formato
que devuelven los DAO de memoria y de Firebase (strings JSON con "id", fechas
'YYYY-MM-DD HH:MM:SS' y el nombre del genero), por eso el Model, el Controller
y las vistas funcionan igual en los tres modos.

La cookie de sesion de C8 la pone el middleware en cliente.sesion_c8.
"""
import json
from datetime import datetime

from ..interfaceUserDAO import InterfaceUserDAO
from ..interfaceSongDAO import InterfaceSongDAO
from ..interfaceMusicgenreDAO import InterfaceMusicgenreDAO
from ..interfaceArtistDAO import InterfaceArtistDAO
from ..interfaceEventDAO import InterfaceEventDAO
from ..interfacePassDAO import InterfacePassDAO
from ..interfaceTicketDAO import InterfaceTicketDAO
from ..interfaceSpaceDAO import InterfaceSpaceDAO
from ..interfaceMerchDAO import InterfaceMerchDAO
from . import cliente
from .cliente import pedir
from .conversion import con_id, fechas, cargar_generos, nombre_genero

SESSION_SECONDS = 3600
SOLO_STATS = "En modo microservicios las estadisticas salen de GET /stats (Model.get_statistics)"
# Campos del perfil que la web deja cambiar (los mismos que el DAO de memoria).
CAMPOS_PERFIL = ("name", "address", "email", "service_type", "service_description")


def _lista(ruta, campo, conv=None, **kw):
    """GET de una lista. Si C8 falla devuelve [] (la pagina sale vacia, no rota)."""
    status, datos = pedir("GET", ruta, **kw)
    if status != 200 or not isinstance(datos, list):
        return []
    return [conv(d) if conv else con_id(d, campo) for d in datos]


def _uno(ruta):
    """GET de un recurso. Devuelve el dict o {} si no existe o C8 falla."""
    status, datos = pedir("GET", ruta)
    return datos if status == 200 and isinstance(datos, dict) else {}


# ---------------------------------------------------------------- Usuarios
class MicroserviciosUserDAO(InterfaceUserDAO):

    @staticmethod
    def _public(u):
        """Mismo formato que MemoryUserDAO._public()."""
        return {
            "id": u.get("user_id"), "email": u.get("email") or "", "name": u.get("name") or "",
            "address": u.get("address") or "", "role": u.get("role") or "client",
            "service_type": u.get("service_type") or "",
            "service_description": u.get("service_description") or "",
        }

    def _sesion(self, ruta, cuerpo):
        """Login en C8 + GET /me. Devuelve los datos del usuario con "session" dentro, o {}."""
        cookie = cliente.iniciar_sesion(ruta, cuerpo)
        if not cookie:
            return {}
        status, me = pedir("GET", "/me", cookie=cookie)
        if status != 200 or not me:
            cliente.cerrar_sesion_c8(cookie)
            return {}
        data = self._public(me)
        data["exp"] = int(datetime.now().timestamp()) + SESSION_SECONDS
        data["session"] = {
            "id_user": data["id"], "email_user": data["email"],
            "name": data["name"], "role": data["role"], "exp": data["exp"],
            "c8_session_id": cookie,          # la usan el middleware y el logout
        }
        return data

    def checking_user(self, token):
        return json.dumps(self._sesion("/auth/session", {"id_token": token}))

    def demo_login(self, role):
        """Solo en este modo: sesion de C8 para demo_<rol>. Devuelve el dict de sesion de PI."""
        return self._sesion("/auth/demo-session", {"role": role}).get("session")

    def get_user(self, user_id):
        # C8 solo deja leer el usuario de la sesion actual.
        me = _uno("/me")
        return json.dumps(self._public(me) if me else {})

    def create_user(self, user_dto):
        return True     # en este modo los usuarios los crea C1 al iniciar sesion

    def update_user(self, user_id, data):
        # Solo el perfil de quien tiene la sesion (C8 saca el usuario de la cookie).
        cambios = {k: v for k, v in (data or {}).items() if k in CAMPOS_PERFIL}
        status, _ = pedir("PATCH", "/me", json=cambios)
        return status == 200

    def get_providers(self):
        return json.dumps([{"name": p.get("name") or "",
                            "service_type": p.get("service_type") or "",
                            "service_description": p.get("service_description") or ""}
                           for p in _lista("/providers", None, conv=lambda p: p)])

    def get_all_users(self):
        return json.dumps([{"id": u.get("user_id"), "name": u.get("name") or "",
                            "email": u.get("email") or "", "role": u.get("role") or "client",
                            "service_type": u.get("service_type") or ""}
                           for u in _lista("/admin/users", None, conv=lambda u: u)])


# ---------------------------------------------------------------- Musica
def _cancion(s, generos):
    out = fechas(con_id(s, "song_id"))
    out["musicgenre"] = nombre_genero(s.get("musicgenre"), generos)
    return out


def _artista(a, generos):
    out = con_id(a, "artist_id")
    out["musicgenre"] = nombre_genero(a.get("musicgenre"), generos)
    return out


class MicroserviciosSongDAO(InterfaceSongDAO):
    def get_songs(self):
        generos = cargar_generos(pedir)
        return json.dumps(_lista("/c3/songs", None, conv=lambda s: _cancion(s, generos)))

    def get_songs_by_artist(self, artist_id):
        generos = cargar_generos(pedir)
        detalle = _uno(f"/artists/{artist_id}")
        return json.dumps([_cancion(s, generos) for s in detalle.get("songs", [])])


class MicroserviciosMusicgenreDAO(InterfaceMusicgenreDAO):
    def get_musicgenres(self):
        return json.dumps(_lista("/c3/genres", "genre_id"))


class MicroserviciosArtistDAO(InterfaceArtistDAO):
    def get_artists(self):
        generos = cargar_generos(pedir)
        return json.dumps(_lista("/artists", None, conv=lambda a: _artista(a, generos)))

    def get_artist(self, artist_id):
        detalle = _uno(f"/artists/{artist_id}")
        if not detalle.get("artist"):
            return json.dumps({})
        return json.dumps(_artista(detalle["artist"], cargar_generos(pedir)))

    def get_artists_by_event(self, event_id):
        generos = cargar_generos(pedir)
        detalle = _uno(f"/events/{event_id}")
        return json.dumps([_artista(a, generos) for a in detalle.get("artists", [])])


# ---------------------------------------------------------------- Eventos y pases
class MicroserviciosEventDAO(InterfaceEventDAO):
    def get_events(self):
        return json.dumps(_lista("/events", "event_id"))

    def get_event(self, event_id):
        detalle = _uno(f"/events/{event_id}")
        return json.dumps(con_id(detalle.get("event"), "event_id"))

    def search_events(self, name=None, date_from=None, date_to=None):
        params = {k: v for k, v in (("name", name), ("date_from", date_from),
                                    ("date_to", date_to)) if v}
        return json.dumps(_lista("/events", "event_id", params=params))


class MicroserviciosPassDAO(InterfacePassDAO):
    def get_passes_by_event(self, event_id):
        detalle = _uno(f"/events/{event_id}")
        return json.dumps([con_id(p, "pass_id") for p in detalle.get("passes", [])])

    def get_pass(self, pass_id):
        return json.dumps(con_id(_uno(f"/c5/passes/{pass_id}"), "pass_id"))


# ---------------------------------------------------------------- Entradas
class MicroserviciosTicketDAO(InterfaceTicketDAO):
    def get_tickets_by_user(self, user_id):
        # C8 solo da las entradas de quien tiene la sesion (el dashboard pide las suyas).
        return json.dumps(_lista("/me/tickets", None,
                                 conv=lambda t: fechas(con_id(t, "ticket_id"))))

    def get_ticket(self, ticket_id):
        # C8 no tiene GET de una entrada suelta: se busca entre las de la sesion.
        for t in json.loads(self.get_tickets_by_user(None)):
            if t["id"] == ticket_id:
                return json.dumps(t)
        return json.dumps({})

    def get_all_tickets(self):
        raise NotImplementedError(SOLO_STATS)

    def create_ticket(self, ticket_dto):
        """Compra en C5 via C8. Solo se manda el abono: usuario, precio y nombres los pone C5."""
        status, datos = pedir("POST", "/tickets", json={"pass_id": ticket_dto.get_pass_id()})
        if status == 201 and datos:
            return datos.get("ticket_id")
        return None

    def request_cancellation(self, ticket_id, user_id):
        # C8/C5 comprueban que la entrada es de quien tiene la sesion.
        status, _ = pedir("POST", f"/tickets/{ticket_id}/cancellation")
        return status == 200

    def get_cancellation_requests(self):
        return json.dumps(_lista("/admin/cancellations", None,
                                 conv=lambda t: fechas(con_id(t, "ticket_id"))))

    def resolve_cancellation(self, ticket_id, approve):
        status, _ = pedir("POST", f"/admin/cancellations/{ticket_id}/resolution",
                          json={"approve": bool(approve)})
        return status == 200


# ---------------------------------------------------------------- Espacios
class MicroserviciosSpaceDAO(InterfaceSpaceDAO):
    def get_spaces(self):
        return json.dumps(_lista("/spaces", "space_id"))

    def get_space(self, space_id):
        return json.dumps(con_id(_uno(f"/spaces/{space_id}"), "space_id"))

    def search_spaces(self, space_type=None, max_size=None, location=None, max_price=None):
        params = {k: v for k, v in (("space_type", space_type), ("max_size", max_size),
                                    ("location", location), ("max_price", max_price))
                  if v is not None and v != ""}
        # Como en memoria y Firebase, la busqueda solo muestra los espacios libres.
        return json.dumps([s for s in _lista("/spaces", "space_id", params=params)
                           if s.get("status") == "free"])

    def request_rental(self, space_id, provider_id):
        # 409 = el espacio ya no esta libre -> False, como en memoria.
        status, _ = pedir("POST", f"/spaces/{space_id}/rentals", json={})
        return status == 201

    def get_spaces_by_provider(self, provider_id):
        """
        C8 da las solicitudes del proveedor (GET /me/rentals) y PI muestra espacios:
        pendiente -> 'requested', aprobada -> 'rented'. Las rechazadas no salen,
        igual que en memoria (el espacio vuelve a quedar libre).
        """
        estados = {"pending": "requested", "approved": "rented"}
        out = []
        for r in _lista("/me/rentals", None, conv=lambda r: r):
            if r.get("status") in estados and r.get("space"):
                espacio = con_id(r["space"], "space_id")
                espacio["status"] = estados[r["status"]]
                espacio["rented_by"] = provider_id
                out.append(espacio)
        return json.dumps(out)

    @staticmethod
    def _pendientes():
        """Solicitudes pendientes de C4 (GET /admin/rentals ya filtra status=pending)."""
        return [r for r in _lista("/admin/rentals", None, conv=lambda r: r)
                if r.get("status", "pending") == "pending"]

    def get_rental_requests(self):
        # El panel de admin de PI muestra espacios, no solicitudes.
        out = []
        for r in self._pendientes():
            espacio = con_id(r.get("space") or {"space_id": r.get("space_id")}, "space_id")
            espacio["status"] = "requested"
            espacio["rented_by"] = r.get("provider_id")
            out.append(espacio)
        return json.dumps(out)

    def resolve_rental(self, space_id, approve):
        """PI resuelve por espacio y la API por solicitud: se busca la pendiente de ese espacio."""
        for r in self._pendientes():
            if r.get("space_id") == space_id:
                status, _ = pedir("POST", f"/admin/rentals/{r['rental_id']}/resolution",
                                  json={"approve": bool(approve)})
                return status == 200
        return False


# ---------------------------------------------------------------- Merchandising
class MicroserviciosMerchDAO(InterfaceMerchDAO):
    def get_merch(self):
        return json.dumps(_lista("/merch", "merch_id"))

    def get_merch_item(self, merch_id):
        for m in _lista("/merch", "merch_id"):
            if m["id"] == merch_id:
                return json.dumps(m)
        return json.dumps({})

    def buy_merch(self, order_dto):
        """Pedido en C6 via C8. Precio, nombre y usuario los pone C6."""
        status, datos = pedir("POST", "/orders", json={"merch_id": order_dto.get_merch_id(),
                                                       "quantity": order_dto.get_quantity()})
        if status == 201 and datos:
            return datos.get("order_id")
        return None

    def get_orders_by_user(self, user_id):
        return json.dumps(_lista("/me/orders", None,
                                 conv=lambda o: fechas(con_id(o, "order_id"))))

    def get_all_orders(self):
        raise NotImplementedError(SOLO_STATS)
