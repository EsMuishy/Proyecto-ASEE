from ....dao.interfaceSpaceDAO import InterfaceSpaceDAO
from ....dto.spaceDTO import SpaceDTO, SpacesDTO
import json


class FirebaseSpaceDAO(InterfaceSpaceDAO):

    def __init__(self, collection):
        self.collection = collection

    def _doc_to_dto(self, doc):
        d = doc.to_dict()
        s = SpaceDTO()
        s.set_id(doc.id)
        s.set_space_type(d.get("space_type", ""))
        s.set_event_id(d.get("event_id", ""))
        s.set_event_name(d.get("event_name", ""))
        s.set_location(d.get("location", ""))
        s.set_dimensions(d.get("dimensions", ""))
        s.set_size(d.get("size", 0))
        s.set_included_services(d.get("included_services", []))
        s.set_price(d.get("price", 0.0))
        s.set_status(d.get("status", "free"))
        s.set_rented_by(d.get("rented_by", ""))
        return s

    def get_spaces(self):
        spaces = SpacesDTO()
        try:
            for doc in self.collection.stream():
                spaces.insertSpace(self._doc_to_dto(doc).spacedto_to_dict())
        except Exception as e:
            print(e)
        return spaces.spacelist_to_json()

    def get_space(self, space_id):
        s = SpaceDTO()
        try:
            doc = self.collection.document(space_id).get()
            if doc.exists:
                s = self._doc_to_dto(doc)
        except Exception as e:
            print(e)
        return json.dumps(s.spacedto_to_dict())

    def search_spaces(self, space_type=None, max_size=None, location=None, max_price=None):
        """
        Busqueda de espacios libres con filtros opcionales por tipo, tamaño
        maximo, ubicacion (subcadena) y precio maximo. Filtrado en memoria.
        """
        spaces = SpacesDTO()
        try:
            for doc in self.collection.stream():
                d = self._doc_to_dto(doc).spacedto_to_dict()
                if d.get("status") != "free":
                    continue
                ok = True
                if space_type:
                    ok = (d.get("space_type", "") or "").lower() == space_type.lower()
                if ok and location:
                    ok = location.lower() in (d.get("location", "") or "").lower()
                if ok and max_size is not None:
                    try:
                        ok = float(d.get("size", 0)) <= float(max_size)
                    except (TypeError, ValueError):
                        ok = True
                if ok and max_price is not None:
                    try:
                        ok = float(d.get("price", 0)) <= float(max_price)
                    except (TypeError, ValueError):
                        ok = True
                if ok:
                    spaces.insertSpace(d)
        except Exception as e:
            print(e)
        return spaces.spacelist_to_json()

    def request_rental(self, space_id, provider_id):
        """
        Solicita el alquiler de un espacio libre. Queda en estado 'requested'
        a la espera de que el administrador lo apruebe o rechace.
        """
        try:
            doc = self.collection.document(space_id).get()
            if not doc.exists:
                return False
            if doc.to_dict().get("status") != "free":
                return False
            self.collection.document(space_id).update(
                {"status": "requested", "rented_by": provider_id})
            return True
        except Exception as e:
            print(e)
            return False

    def get_rental_requests(self):
        """Solicitudes de alquiler pendientes (estado 'requested') para el admin."""
        spaces = SpacesDTO()
        try:
            query = self.collection.where("status", "==", "requested").stream()
            for doc in query:
                spaces.insertSpace(self._doc_to_dto(doc).spacedto_to_dict())
        except Exception as e:
            print(e)
        return spaces.spacelist_to_json()

    def resolve_rental(self, space_id, approve):
        """Admin aprueba (rented) o rechaza (free, sin proveedor) un alquiler."""
        try:
            if approve:
                self.collection.document(space_id).update({"status": "rented"})
            else:
                self.collection.document(space_id).update(
                    {"status": "free", "rented_by": ""})
            return True
        except Exception as e:
            print(e)
            return False

    def get_spaces_by_provider(self, provider_id):
        """Historial de espacios/eventos en los que ha participado el proveedor."""
        spaces = SpacesDTO()
        try:
            query = self.collection.where("rented_by", "==", provider_id).stream()
            for doc in query:
                spaces.insertSpace(self._doc_to_dto(doc).spacedto_to_dict())
        except Exception as e:
            print(e)
        return spaces.spacelist_to_json()
