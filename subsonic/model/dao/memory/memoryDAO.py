"""
Implementaciones de los DAO usando datos en memoria (modo DEMO / sin conexion).

Cada clase implementa la MISMA interfaz que su equivalente de Firebase y
devuelve exactamente el MISMO formato (strings JSON), por eso el Model, el
Controller y las vistas funcionan igual en los dos modos.

Los datos viven en memory_store.py. Todo lo que se cree (entradas, pedidos,
alquileres...) se pierde al reiniciar el servidor.
"""
import json
import uuid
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
from . import memory_store as store


def _new_id(prefix):
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- Usuarios
class MemoryUserDAO(InterfaceUserDAO):

    @staticmethod
    def _public(u):
        """Mismo formato que devuelve UserDTO.userdto_to_json() en Firebase."""
        return {
            "id": u["user_id"], "email": u["email"], "name": u["name"],
            "address": u.get("address", ""), "role": u["role"],
            "service_type": u.get("service_type", ""),
            "service_description": u.get("service_description", ""),
        }

    def checking_user(self, token):
        # En modo demo no hay Firebase Auth: cualquier token entra como cliente.
        # (El login normal en demo se hace con /demo-login/<rol>.)
        u = store.USERS["demo_client"]
        data = self._public(u)
        session = {
            "id_user": u["user_id"], "email_user": u["email"],
            "name": u["name"], "role": u["role"],
            "exp": int(datetime.now().timestamp()) + 3600,
        }
        data["exp"] = session["exp"]
        data["session"] = session
        return json.dumps(data)

    def get_user(self, user_id):
        u = store.USERS.get(user_id)
        return json.dumps(self._public(u) if u else {})

    def create_user(self, user_dto):
        store.USERS[user_dto.get_id()] = {
            "user_id": user_dto.get_id(), "email": user_dto.get_email(),
            "name": user_dto.get_name(), "address": user_dto.get_address() or "",
            "role": user_dto.get_role() or "client",
            "service_type": user_dto.get_service_type() or "",
            "service_description": user_dto.get_service_description() or "",
        }
        return True

    def update_user(self, user_id, data):
        u = store.USERS.get(user_id)
        if not u:
            return False
        allowed = {"name", "address", "email", "service_type", "service_description"}
        for k, v in data.items():
            if k in allowed:
                u[k] = v
        return True

    def get_providers(self):
        return json.dumps([
            {"name": u["name"], "service_type": u.get("service_type", ""),
             "service_description": u.get("service_description", "")}
            for u in store.USERS.values() if u["role"] == "provider"])

    def get_all_users(self):
        return json.dumps([
            {"id": u["user_id"], "name": u["name"], "email": u["email"],
             "role": u["role"], "service_type": u.get("service_type", "")}
            for u in store.USERS.values()])


# ---------------------------------------------------------------- Musica
class MemorySongDAO(InterfaceSongDAO):
    def get_songs(self):
        return json.dumps(store.SONGS)

    def get_songs_by_artist(self, artist_id):
        return json.dumps([s for s in store.SONGS if s["artist_id"] == artist_id])


class MemoryMusicgenreDAO(InterfaceMusicgenreDAO):
    def get_musicgenres(self):
        return json.dumps(store.GENRES)


class MemoryArtistDAO(InterfaceArtistDAO):
    def get_artists(self):
        return json.dumps(list(store.ARTISTS.values()))

    def get_artist(self, artist_id):
        return json.dumps(store.ARTISTS.get(artist_id, {}))

    def get_artists_by_event(self, event_id):
        ev = store.EVENTS.get(event_id, {})
        ids = ev.get("artists", [])
        return json.dumps([store.ARTISTS[i] for i in ids if i in store.ARTISTS])


# ---------------------------------------------------------------- Eventos y pases
class MemoryEventDAO(InterfaceEventDAO):
    def get_events(self):
        return json.dumps(list(store.EVENTS.values()))

    def get_event(self, event_id):
        return json.dumps(store.EVENTS.get(event_id, {}))

    def search_events(self, name=None, date_from=None, date_to=None):
        out = []
        for e in store.EVENTS.values():
            ok = True
            if name:
                ok = name.lower() in e.get("name", "").lower()
            if ok and date_from:
                ok = e.get("date", "") >= date_from
            if ok and date_to:
                ok = e.get("date", "") <= date_to
            if ok:
                out.append(e)
        return json.dumps(out)


class MemoryPassDAO(InterfacePassDAO):
    def get_passes_by_event(self, event_id):
        return json.dumps([p for p in store.PASSES if p["event_id"] == event_id])

    def get_pass(self, pass_id):
        for p in store.PASSES:
            if p["id"] == pass_id:
                return json.dumps(p)
        return json.dumps({})


# ---------------------------------------------------------------- Entradas
class MemoryTicketDAO(InterfaceTicketDAO):
    def get_tickets_by_user(self, user_id):
        return json.dumps([t for t in store.TICKETS.values()
                           if t["user_id"] == user_id])

    def get_ticket(self, ticket_id):
        return json.dumps(store.TICKETS.get(ticket_id, {}))

    def get_all_tickets(self):
        return json.dumps(list(store.TICKETS.values()))

    def create_ticket(self, ticket_dto):
        data = ticket_dto.ticketdto_to_dict()
        new_id = _new_id("ticket")
        data["id"] = new_id
        data["purchase_date"] = _now()
        data["status"] = "active"
        store.TICKETS[new_id] = data
        return new_id

    def request_cancellation(self, ticket_id, user_id):
        t = store.TICKETS.get(ticket_id)
        if not t or t["user_id"] != user_id:
            return False
        t["status"] = "cancellation_requested"
        return True

    def get_cancellation_requests(self):
        return json.dumps([t for t in store.TICKETS.values()
                           if t.get("status") == "cancellation_requested"])

    def resolve_cancellation(self, ticket_id, approve):
        t = store.TICKETS.get(ticket_id)
        if not t:
            return False
        t["status"] = "cancelled" if approve else "active"
        return True


# ---------------------------------------------------------------- Espacios
class MemorySpaceDAO(InterfaceSpaceDAO):
    def get_spaces(self):
        return json.dumps(list(store.SPACES.values()))

    def get_space(self, space_id):
        return json.dumps(store.SPACES.get(space_id, {}))

    def search_spaces(self, space_type=None, max_size=None, location=None, max_price=None):
        out = []
        for s in store.SPACES.values():
            if s.get("status") != "free":
                continue
            ok = True
            if space_type:
                ok = s.get("space_type", "").lower() == space_type.lower()
            if ok and location:
                ok = location.lower() in s.get("location", "").lower()
            if ok and max_size is not None:
                ok = float(s.get("size", 0)) <= float(max_size)
            if ok and max_price is not None:
                ok = float(s.get("price", 0)) <= float(max_price)
            if ok:
                out.append(s)
        return json.dumps(out)

    def request_rental(self, space_id, provider_id):
        s = store.SPACES.get(space_id)
        if not s or s.get("status") != "free":
            return False
        s["status"] = "requested"
        s["rented_by"] = provider_id
        return True

    def get_rental_requests(self):
        return json.dumps([s for s in store.SPACES.values()
                           if s.get("status") == "requested"])

    def resolve_rental(self, space_id, approve):
        s = store.SPACES.get(space_id)
        if not s:
            return False
        if approve:
            s["status"] = "rented"
        else:
            s["status"] = "free"
            s["rented_by"] = ""
        return True

    def get_spaces_by_provider(self, provider_id):
        return json.dumps([s for s in store.SPACES.values()
                           if s.get("rented_by") == provider_id])


# ---------------------------------------------------------------- Merchandising
class MemoryMerchDAO(InterfaceMerchDAO):
    def get_merch(self):
        return json.dumps(list(store.MERCH.values()))

    def get_merch_item(self, merch_id):
        return json.dumps(store.MERCH.get(merch_id, {}))

    def buy_merch(self, order_dto):
        data = order_dto.merchorderdto_to_dict()
        new_id = _new_id("morder")
        data["id"] = new_id
        data["purchase_date"] = _now()
        store.MERCH_ORDERS[new_id] = data
        return new_id

    def get_orders_by_user(self, user_id):
        return json.dumps([o for o in store.MERCH_ORDERS.values()
                           if o["user_id"] == user_id])

    def get_all_orders(self):
        return json.dumps(list(store.MERCH_ORDERS.values()))
