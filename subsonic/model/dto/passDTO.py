import json


class PassesDTO:
    def __init__(self):
        self.passlist = []

    def insertPass(self, elem):
        self.passlist.append(elem)

    def passlist_to_json(self):
        return json.dumps(self.passlist)


class PassDTO:
    """
    Un pase es un paquete de entradas con diferentes servicios durante el evento.
    Un evento puede tener uno o varios pases con distintas opciones y precios.
    """

    def __init__(self):
        self.id = None
        self.event_id = None
        self.name = None
        self.price = None
        self.services = []     # servicios incluidos en el pase
        self.description = None

    def is_Empty(self):
        return self.id is None and self.event_id is None

    def get_id(self):
        return self.id

    def set_id(self, id):
        self.id = id

    def get_event_id(self):
        return self.event_id

    def set_event_id(self, event_id):
        self.event_id = event_id

    def get_name(self):
        return self.name

    def set_name(self, name):
        self.name = name

    def get_price(self):
        return self.price

    def set_price(self, price):
        self.price = price

    def get_services(self):
        return self.services

    def set_services(self, services):
        self.services = services

    def get_description(self):
        return self.description

    def set_description(self, description):
        self.description = description

    def passdto_to_dict(self):
        return {
            "id": self.id,
            "event_id": self.event_id,
            "name": self.name,
            "price": self.price,
            "services": self.services,
            "description": self.description,
        }
