import json


class EventsDTO:
    def __init__(self):
        self.eventlist = []

    def insertEvent(self, elem):
        self.eventlist.append(elem)

    def eventlist_to_json(self):
        return json.dumps(self.eventlist)


class EventDTO:
    """
    Evento / slot de la escaleta del festival.
    Información reducida: image, name, date.
    Información ampliada: + description, location, price, artists[], services[].
    """

    def __init__(self):
        self.id = None
        self.name = None
        self.date = None
        self.image = None
        self.description = None
        self.location = None
        self.price = None
        self.artists = []     # lista de ids de artistas
        self.services = []    # lista de servicios disponibles

    def is_Empty(self):
        return self.id is None and self.name is None

    def get_id(self):
        return self.id

    def set_id(self, id):
        self.id = id

    def get_name(self):
        return self.name

    def set_name(self, name):
        self.name = name

    def get_date(self):
        return self.date

    def set_date(self, date):
        self.date = date

    def get_image(self):
        return self.image

    def set_image(self, image):
        self.image = image

    def get_description(self):
        return self.description

    def set_description(self, description):
        self.description = description

    def get_location(self):
        return self.location

    def set_location(self, location):
        self.location = location

    def get_price(self):
        return self.price

    def set_price(self, price):
        self.price = price

    def get_artists(self):
        return self.artists

    def set_artists(self, artists):
        self.artists = artists

    def get_services(self):
        return self.services

    def set_services(self, services):
        self.services = services

    def eventdto_to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "date": str(self.date),
            "image": self.image,
            "description": self.description,
            "location": self.location,
            "price": self.price,
            "artists": self.artists,
            "services": self.services,
        }
