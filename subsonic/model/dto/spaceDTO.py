import json


class SpacesDTO:
    def __init__(self):
        self.spacelist = []

    def insertSpace(self, elem):
        self.spacelist.append(elem)

    def spacelist_to_json(self):
        return json.dumps(self.spacelist)


class SpaceDTO:
    """
    Espacio para proveedores de servicios dentro de un evento.
    Info reducida: space_type, event, location.
    Info ampliada: + dimensions, included_services, price.
    status: "free" o "rented". Si está alquilado, rented_by guarda el id del proveedor.
    """

    def __init__(self):
        self.id = None
        self.space_type = None       # tipo de espacio (food truck, merch, etc.)
        self.event_id = None
        self.event_name = None
        self.location = None
        self.dimensions = None
        self.size = None             # tamaño en m2 (para filtrar)
        self.included_services = []
        self.price = None
        self.status = None
        self.rented_by = None

    def is_Empty(self):
        return self.id is None and self.space_type is None

    def get_id(self):
        return self.id

    def set_id(self, id):
        self.id = id

    def get_space_type(self):
        return self.space_type

    def set_space_type(self, space_type):
        self.space_type = space_type

    def get_event_id(self):
        return self.event_id

    def set_event_id(self, event_id):
        self.event_id = event_id

    def get_event_name(self):
        return self.event_name

    def set_event_name(self, event_name):
        self.event_name = event_name

    def get_location(self):
        return self.location

    def set_location(self, location):
        self.location = location

    def get_dimensions(self):
        return self.dimensions

    def set_dimensions(self, dimensions):
        self.dimensions = dimensions

    def get_size(self):
        return self.size

    def set_size(self, size):
        self.size = size

    def get_included_services(self):
        return self.included_services

    def set_included_services(self, included_services):
        self.included_services = included_services

    def get_price(self):
        return self.price

    def set_price(self, price):
        self.price = price

    def get_status(self):
        return self.status

    def set_status(self, status):
        self.status = status

    def get_rented_by(self):
        return self.rented_by

    def set_rented_by(self, rented_by):
        self.rented_by = rented_by

    def spacedto_to_dict(self):
        return {
            "id": self.id,
            "space_type": self.space_type,
            "event_id": self.event_id,
            "event_name": self.event_name,
            "location": self.location,
            "dimensions": self.dimensions,
            "size": self.size,
            "included_services": self.included_services,
            "price": self.price,
            "status": self.status,
            "rented_by": self.rented_by,
        }
