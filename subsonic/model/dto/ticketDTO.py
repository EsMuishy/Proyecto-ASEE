import json


class TicketsDTO:
    def __init__(self):
        self.ticketlist = []

    def insertTicket(self, elem):
        self.ticketlist.append(elem)

    def ticketlist_to_json(self):
        return json.dumps(self.ticketlist)


class TicketDTO:
    """
    Entrada adquirida por un cliente a partir de un pase de un evento.
    status puede ser: "active", "cancellation_requested", "cancelled".
    """

    def __init__(self):
        self.id = None
        self.user_id = None
        self.event_id = None
        self.pass_id = None
        self.event_name = None
        self.pass_name = None
        self.price = None
        self.purchase_date = None
        self.status = None

    def is_Empty(self):
        return self.id is None and self.user_id is None

    def get_id(self):
        return self.id

    def set_id(self, id):
        self.id = id

    def get_user_id(self):
        return self.user_id

    def set_user_id(self, user_id):
        self.user_id = user_id

    def get_event_id(self):
        return self.event_id

    def set_event_id(self, event_id):
        self.event_id = event_id

    def get_pass_id(self):
        return self.pass_id

    def set_pass_id(self, pass_id):
        self.pass_id = pass_id

    def get_event_name(self):
        return self.event_name

    def set_event_name(self, event_name):
        self.event_name = event_name

    def get_pass_name(self):
        return self.pass_name

    def set_pass_name(self, pass_name):
        self.pass_name = pass_name

    def get_price(self):
        return self.price

    def set_price(self, price):
        self.price = price

    def get_purchase_date(self):
        return self.purchase_date

    def set_purchase_date(self, purchase_date):
        self.purchase_date = purchase_date

    def get_status(self):
        return self.status

    def set_status(self, status):
        self.status = status

    def ticketdto_to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "event_id": self.event_id,
            "pass_id": self.pass_id,
            "event_name": self.event_name,
            "pass_name": self.pass_name,
            "price": self.price,
            "purchase_date": str(self.purchase_date),
            "status": self.status,
        }
