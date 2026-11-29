from ....dao.interfaceTicketDAO import InterfaceTicketDAO
from ....dto.ticketDTO import TicketDTO, TicketsDTO
from datetime import datetime
import json


class FirebaseTicketDAO(InterfaceTicketDAO):

    def __init__(self, collection):
        self.collection = collection

    def _doc_to_dto(self, doc):
        d = doc.to_dict()
        t = TicketDTO()
        t.set_id(doc.id)
        t.set_user_id(d.get("user_id", ""))
        t.set_event_id(d.get("event_id", ""))
        t.set_pass_id(d.get("pass_id", ""))
        t.set_event_name(d.get("event_name", ""))
        t.set_pass_name(d.get("pass_name", ""))
        t.set_price(d.get("price", 0.0))
        t.set_purchase_date(d.get("purchase_date", ""))
        t.set_status(d.get("status", "active"))
        return t

    def get_tickets_by_user(self, user_id):
        """Solo devuelve las entradas pertenecientes a ese user_id (privacidad)."""
        tickets = TicketsDTO()
        try:
            query = self.collection.where("user_id", "==", user_id).stream()
            for doc in query:
                tickets.insertTicket(self._doc_to_dto(doc).ticketdto_to_dict())
        except Exception as e:
            print(e)
        return tickets.ticketlist_to_json()

    def get_ticket(self, ticket_id):
        t = TicketDTO()
        try:
            doc = self.collection.document(ticket_id).get()
            if doc.exists:
                t = self._doc_to_dto(doc)
        except Exception as e:
            print(e)
        return json.dumps(t.ticketdto_to_dict())

    def get_all_tickets(self):
        """Todas las entradas (para las estadisticas del admin)."""
        tickets = TicketsDTO()
        try:
            for doc in self.collection.stream():
                tickets.insertTicket(self._doc_to_dto(doc).ticketdto_to_dict())
        except Exception as e:
            print(e)
        return tickets.ticketlist_to_json()

    def create_ticket(self, ticket_dto):
        try:
            data = ticket_dto.ticketdto_to_dict()
            data.pop("id", None)
            data["purchase_date"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            data["status"] = "active"
            ref = self.collection.document()
            ref.set(data)
            return ref.id
        except Exception as e:
            print(e)
            return None

    def request_cancellation(self, ticket_id, user_id):
        """
        Marca la entrada como 'cancellation_requested' solo si pertenece
        al usuario que lo solicita (no puede tocar entradas ajenas).
        """
        try:
            doc = self.collection.document(ticket_id).get()
            if not doc.exists:
                return False
            if doc.to_dict().get("user_id") != user_id:
                return False
            self.collection.document(ticket_id).update(
                {"status": "cancellation_requested"})
            return True
        except Exception as e:
            print(e)
            return False

    def get_cancellation_requests(self):
        """Entradas con cancelacion solicitada (para el admin)."""
        tickets = TicketsDTO()
        try:
            query = self.collection.where(
                "status", "==", "cancellation_requested").stream()
            for doc in query:
                tickets.insertTicket(self._doc_to_dto(doc).ticketdto_to_dict())
        except Exception as e:
            print(e)
        return tickets.ticketlist_to_json()

    def resolve_cancellation(self, ticket_id, approve):
        """Admin aprueba (cancelled) o rechaza (active) una cancelacion."""
        try:
            new_status = "cancelled" if approve else "active"
            self.collection.document(ticket_id).update({"status": new_status})
            return True
        except Exception as e:
            print(e)
            return False
