import json
import socket

import settings
from .dto.ticketDTO import TicketDTO
from .dto.merchOrderDTO import MerchOrderDTO


def _internet_ok(host="firestore.googleapis.com", port=443, timeout=3):
    """Comprobacion rapida de conexion. Evita que la app se quede colgada
    intentando hablar con Firestore cuando no hay Internet."""
    try:
        socket.create_connection((host, port), timeout=timeout).close()
        return True
    except OSError:
        return False


def _credentials_ok():
    """True si existe un credentials.json con pinta de clave de servicio."""
    try:
        with open(settings.CREDENTIALS_PATH, "r", encoding="utf-8-sig") as f:
            cred = json.load(f)
        if cred.get("type") == "service_account":
            return True
        print("credentials.json no tiene 'type': 'service_account'.")
    except FileNotFoundError:
        print("No se encontro model/dao/firebase/credentials.json.")
    except json.JSONDecodeError:
        print("credentials.json no es un JSON valido.")
    return False


class Model:
    """
    Capa Model (logica de negocio).

    1. Elige la factory de datos segun settings.get_mode():
         - FirebaseDAOFactory -> Firestore
         - MemoryDAOFactory   -> datos en memoria (demo / sin conexion)
    2. Pide a la factory un DAO por entidad.
    3. Expone al controller metodos de negocio que devuelven strings JSON.

    Gracias al patron Factory + interfaces DAO, el resto del codigo NO sabe
    (ni le importa) de donde salen los datos.
    """

    def __init__(self):
        requested = settings.get_mode()
        self.factory = None
        self.mode = "memory"

        if requested == "microservicios":
            from .dao.microservicios.microserviciosDAOFactory import MicroserviciosDAOFactory
            self.factory = MicroserviciosDAOFactory()
            self.mode = "microservicios"
            print(f">>> MODO MICROSERVICIOS: datos a traves de C8 ({settings.get_url_c8()}).")

        if requested in ("auto", "firebase"):
            try:
                if not _credentials_ok():
                    raise RuntimeError("sin credenciales")
                if requested == "auto" and not _internet_ok():
                    raise RuntimeError("sin conexion a Internet")
                from .dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
                self.factory = FirebaseDAOFactory()
                self.mode = "firebase"
                print(">>> MODO FIREBASE: usando Firestore.")
            except Exception as e:
                if requested == "firebase":
                    # Si lo has pedido explicitamente, mejor fallar que engañarte.
                    raise RuntimeError(f"No se pudo iniciar Firebase: {e}") from e
                print(f"Firebase no disponible ({e}).")

        if self.factory is None:
            from .dao.memory.memoryDAOFactory import MemoryDAOFactory
            self.factory = MemoryDAOFactory()
            self.mode = "memory"
            print(">>> MODO DEMO: datos en memoria (sin Firebase). "
                  "Lo que crees se pierde al reiniciar.")

        self.userDAO = self.factory.getUserDao()
        self.songDAO = self.factory.getSongsDAO()
        self.musicgenreDAO = self.factory.getMusicgenreDAO()
        self.artistDAO = self.factory.getArtistDAO()
        self.eventDAO = self.factory.getEventDAO()
        self.passDAO = self.factory.getPassDAO()
        self.ticketDAO = self.factory.getTicketDAO()
        self.spaceDAO = self.factory.getSpaceDAO()
        self.merchDAO = self.factory.getMerchDAO()

    def last_error(self):
        """
        (status, mensaje) del ultimo error de los microservicios en esta peticion
        (por ejemplo 409 "El evento ha finalizado..."), o None. En memoria y
        Firebase siempre None: ahi los DAO solo dicen si salio bien o no.
        """
        if self.mode != "microservicios":
            return None
        from .dao.microservicios.cliente import ultimo_error
        return ultimo_error()

    # ================================================================
    #  USUARIOS / AUTENTICACION
    # ================================================================
    def checking_user_token(self, token):
        return self.userDAO.checking_user(token)

    def get_user(self, user_id):
        return self.userDAO.get_user(user_id)

    def update_user(self, user_id, data):
        return self.userDAO.update_user(user_id, data)

    def get_providers(self):
        return self.userDAO.get_providers()

    def ensure_demo_user(self, role):
        """
        Devuelve el usuario demo de ese rol (demo_client, demo_provider,
        demo_admin). En modo Firebase lo crea en la coleccion 'users' si no
        existe, para que perfil, entradas, etc. funcionen igual que en memoria.
        """
        user_id = "demo_" + role
        user = json.loads(self.userDAO.get_user(user_id))
        if not user.get("id"):
            from .dto.userDTO import UserDTO
            dto = UserDTO()
            dto.set_id(user_id)
            dto.set_email(f"{role}@subsonic.test")
            dto.set_name(f"{role.capitalize()} Demo")
            dto.set_address("")
            dto.set_role(role)
            dto.set_service_type("comida" if role == "provider" else "")
            dto.set_service_description("")
            self.userDAO.create_user(dto)
            user = json.loads(self.userDAO.get_user(user_id))
        return user

    def get_all_users(self):
        return self.userDAO.get_all_users()

    # ================================================================
    #  MUSICA Y ARTISTAS
    # ================================================================
    def get_songs(self):
        return self.songDAO.get_songs()

    def get_songs_by_artist(self, artist_id):
        return self.songDAO.get_songs_by_artist(artist_id)

    def get_musicgenres(self):
        return self.musicgenreDAO.get_musicgenres()

    def get_artists(self):
        return self.artistDAO.get_artists()

    def get_artist(self, artist_id):
        return self.artistDAO.get_artist(artist_id)

    def get_artists_with_song_count(self):
        """Artistas ordenados por nombre, con su numero de canciones (num_songs)."""
        artists = json.loads(self.artistDAO.get_artists())
        songs = json.loads(self.songDAO.get_songs())
        for a in artists:
            a["num_songs"] = sum(1 for s in songs if s.get("artist_id") == a["id"])
        artists.sort(key=lambda a: (a.get("name") or "").lower())
        return json.dumps(artists)

    def get_artist_recommendations(self, artist_id, limit=4):
        """
        Recomendacion sencilla (componente 4 de la practica):
          1) artistas del mismo genero,
          2) si faltan, artistas que comparten evento con el,
        sin repetir y sin incluir al propio artista.
        """
        artists = {a["id"]: a for a in json.loads(self.artistDAO.get_artists())}
        me = artists.get(artist_id)
        if not me:
            return json.dumps([])
        recs = [a for aid, a in artists.items()
                if aid != artist_id and a.get("musicgenre") == me.get("musicgenre")]
        if len(recs) < limit:
            for ev in json.loads(self.eventDAO.get_events()):
                if artist_id in ev.get("artists", []):
                    for aid in ev.get("artists", []):
                        a = artists.get(aid)
                        if a and aid != artist_id and a not in recs:
                            recs.append(a)
        return json.dumps(recs[:limit])

    # ================================================================
    #  EVENTOS (escaleta) Y PASES
    # ================================================================
    def get_events(self):
        events = json.loads(self.eventDAO.get_events())
        events.sort(key=lambda e: e.get("date") or "")
        return json.dumps(events)

    def get_event(self, event_id):
        return self.eventDAO.get_event(event_id)

    def search_events(self, name=None, date_from=None, date_to=None):
        events = json.loads(self.eventDAO.search_events(name, date_from, date_to))
        events.sort(key=lambda e: e.get("date") or "")
        return json.dumps(events)

    def get_event_detail(self, event_id):
        """Detalle ampliado: evento + pases + artistas resueltos."""
        event = json.loads(self.eventDAO.get_event(event_id))
        passes = json.loads(self.passDAO.get_passes_by_event(event_id))
        artists = []
        for aid in event.get("artists", []):
            a = json.loads(self.artistDAO.get_artist(aid))
            if a:
                artists.append(a)
        return json.dumps({"event": event, "passes": passes, "artists": artists})

    def get_passes_by_event(self, event_id):
        return self.passDAO.get_passes_by_event(event_id)

    def get_pass(self, pass_id):
        return self.passDAO.get_pass(pass_id)

    def get_shop_passes(self):
        """Pases agrupados por evento (para la tienda de entradas)."""
        groups = []
        for ev in json.loads(self.get_events()):
            passes = json.loads(self.passDAO.get_passes_by_event(ev["id"]))
            if passes:
                groups.append({"event_id": ev["id"], "event_name": ev["name"],
                               "passes": passes})
        return json.dumps(groups)

    # ================================================================
    #  ENTRADAS
    # ================================================================
    def get_tickets_by_user(self, user_id):
        return self.ticketDAO.get_tickets_by_user(user_id)

    def get_ticket(self, ticket_id):
        return self.ticketDAO.get_ticket(ticket_id)

    def buy_ticket(self, user_id, pass_id):
        """Compra una entrada a partir de un pase, resolviendo evento y precio."""
        pass_data = json.loads(self.passDAO.get_pass(pass_id))
        if not pass_data.get("id"):
            return None
        event_data = json.loads(self.eventDAO.get_event(pass_data.get("event_id")))
        ticket = TicketDTO()
        ticket.set_user_id(user_id)
        ticket.set_event_id(pass_data.get("event_id"))
        ticket.set_pass_id(pass_id)
        ticket.set_event_name(event_data.get("name", ""))
        ticket.set_pass_name(pass_data.get("name", ""))
        ticket.set_price(pass_data.get("price", 0.0))
        return self.ticketDAO.create_ticket(ticket)

    def request_ticket_cancellation(self, ticket_id, user_id):
        return self.ticketDAO.request_cancellation(ticket_id, user_id)

    def get_cancellation_requests(self):
        return self.ticketDAO.get_cancellation_requests()

    def resolve_cancellation(self, ticket_id, approve):
        return self.ticketDAO.resolve_cancellation(ticket_id, approve)

    # ================================================================
    #  ESPACIOS
    # ================================================================
    def get_spaces(self):
        return self.spaceDAO.get_spaces()

    def get_free_spaces(self):
        return json.dumps([s for s in json.loads(self.spaceDAO.get_spaces())
                           if s.get("status") == "free"])

    def get_space(self, space_id):
        return self.spaceDAO.get_space(space_id)

    def search_spaces(self, space_type=None, max_size=None, location=None, max_price=None):
        return self.spaceDAO.search_spaces(space_type, max_size, location, max_price)

    def request_space_rental(self, space_id, provider_id):
        return self.spaceDAO.request_rental(space_id, provider_id)

    def get_spaces_by_provider(self, provider_id):
        return self.spaceDAO.get_spaces_by_provider(provider_id)

    def get_rental_requests(self):
        return self.spaceDAO.get_rental_requests()

    def resolve_rental(self, space_id, approve):
        return self.spaceDAO.resolve_rental(space_id, approve)

    # ================================================================
    #  MERCHANDISING
    # ================================================================
    def get_merch(self):
        return self.merchDAO.get_merch()

    def get_merch_item(self, merch_id):
        return self.merchDAO.get_merch_item(merch_id)

    def buy_merch(self, user_id, merch_id, quantity=1):
        """Compra un producto de merch resolviendo nombre y precio."""
        item = json.loads(self.merchDAO.get_merch_item(merch_id))
        if not item.get("id") or quantity < 1:
            return None
        order = MerchOrderDTO()
        order.set_user_id(user_id)
        order.set_merch_id(merch_id)
        order.set_merch_name(item.get("name", ""))
        order.set_price(item.get("price", 0.0))
        order.set_quantity(quantity)
        return self.merchDAO.buy_merch(order)

    def get_merch_orders_by_user(self, user_id):
        return self.merchDAO.get_orders_by_user(user_id)

    # ================================================================
    #  ESTADISTICAS (componente 4 de la practica) — solo admin
    # ================================================================
    def get_statistics(self):
        """
        Calcula metricas agregadas a partir de los datos de los demas
        componentes (entradas, espacios, merch, usuarios). No guarda nada:
        es un componente de solo lectura.
        """
        if self.mode == "microservicios":
            # C8 GET /stats (C7) ya devuelve exactamente esta misma estructura.
            from .dao.microservicios.cliente import pedir
            status, datos = pedir("GET", "/stats")
            if status == 200 and isinstance(datos, dict):
                return json.dumps(datos)
            # Si C8 o C7 no responden, la pagina sale con todo a cero.
            tickets, spaces, orders, users = [], [], [], []
        else:
            tickets = json.loads(self.ticketDAO.get_all_tickets())
            spaces = json.loads(self.spaceDAO.get_spaces())
            orders = json.loads(self.merchDAO.get_all_orders())
            users = json.loads(self.userDAO.get_all_users())

        # --- Entradas ---
        valid = [t for t in tickets if t.get("status") != "cancelled"]
        by_event, by_pass = {}, {}
        for t in valid:
            e = by_event.setdefault(t.get("event_name") or "—", {"count": 0, "revenue": 0.0})
            e["count"] += 1
            e["revenue"] += float(t.get("price") or 0)
            key = f'{t.get("pass_name") or "—"} ({t.get("event_name") or "—"})'
            by_pass[key] = by_pass.get(key, 0) + 1
        status_count = {}
        for t in tickets:
            st = t.get("status", "active")
            status_count[st] = status_count.get(st, 0) + 1

        # --- Espacios ---
        sp_status = {"free": 0, "requested": 0, "rented": 0}
        for s in spaces:
            st = s.get("status", "free")
            sp_status[st] = sp_status.get(st, 0) + 1
        rental_revenue = sum(float(s.get("price") or 0)
                             for s in spaces if s.get("status") == "rented")
        occupancy = round(100 * sp_status["rented"] / len(spaces), 1) if spaces else 0

        # --- Merch ---
        merch_units, merch_revenue, by_product = 0, 0.0, {}
        for o in orders:
            q = int(o.get("quantity") or 1)
            merch_units += q
            merch_revenue += q * float(o.get("price") or 0)
            name = o.get("merch_name") or "—"
            by_product[name] = by_product.get(name, 0) + q

        # --- Usuarios ---
        roles = {}
        for u in users:
            roles[u.get("role", "client")] = roles.get(u.get("role", "client"), 0) + 1

        ticket_revenue = sum(e["revenue"] for e in by_event.values())
        return json.dumps({
            "tickets": {
                "sold": len(valid),
                "revenue": round(ticket_revenue, 2),
                "by_status": status_count,
                "by_event": sorted(
                    [{"event": k, **v} for k, v in by_event.items()],
                    key=lambda x: x["revenue"], reverse=True),
                "top_passes": sorted(
                    [{"pass": k, "count": v} for k, v in by_pass.items()],
                    key=lambda x: x["count"], reverse=True)[:5],
            },
            "spaces": {
                "total": len(spaces), "by_status": sp_status,
                "occupancy": occupancy, "rental_revenue": round(rental_revenue, 2),
            },
            "merch": {
                "orders": len(orders), "units": merch_units,
                "revenue": round(merch_revenue, 2),
                "top_products": sorted(
                    [{"name": k, "units": v} for k, v in by_product.items()],
                    key=lambda x: x["units"], reverse=True)[:5],
            },
            "users": {"total": len(users), "by_role": roles},
            "total_revenue": round(ticket_revenue + rental_revenue + merch_revenue, 2),
        })
