from ....dao.interfaceEventDAO import InterfaceEventDAO
from ....dto.eventDTO import EventDTO, EventsDTO
import json


class FirebaseEventDAO(InterfaceEventDAO):

    def __init__(self, collection):
        self.collection = collection

    def _doc_to_dto(self, doc):
        d = doc.to_dict()
        e = EventDTO()
        e.set_id(doc.id)
        e.set_name(d.get("name", ""))
        e.set_date(d.get("date", ""))
        e.set_image(d.get("image", ""))
        e.set_description(d.get("description", ""))
        e.set_location(d.get("location", ""))
        e.set_price(d.get("price", 0.0))
        e.set_artists(d.get("artists", []))
        e.set_services(d.get("services", []))
        return e

    def get_events(self):
        events = EventsDTO()
        try:
            for doc in self.collection.stream():
                events.insertEvent(self._doc_to_dto(doc).eventdto_to_dict())
        except Exception as e:
            print(e)
        return events.eventlist_to_json()

    def get_event(self, event_id):
        e = EventDTO()
        try:
            doc = self.collection.document(event_id).get()
            if doc.exists:
                e = self._doc_to_dto(doc)
        except Exception as ex:
            print(ex)
        return json.dumps(e.eventdto_to_dict())

    def search_events(self, name=None, date_from=None, date_to=None):
        """
        Busqueda de eventos por nombre (subcadena, case-insensitive) con
        filtro opcional por rango de fechas (formato 'YYYY-MM-DD').
        El filtrado se hace en memoria para soportar busqueda parcial.
        """
        events = EventsDTO()
        try:
            for doc in self.collection.stream():
                dto = self._doc_to_dto(doc)
                d = dto.eventdto_to_dict()
                ok = True
                if name:
                    ok = name.lower() in (d.get("name", "") or "").lower()
                if ok and date_from:
                    ok = (d.get("date", "") or "") >= date_from
                if ok and date_to:
                    ok = (d.get("date", "") or "") <= date_to
                if ok:
                    events.insertEvent(d)
        except Exception as e:
            print(e)
        return events.eventlist_to_json()
