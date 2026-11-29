from ....dao.interfacePassDAO import InterfacePassDAO
from ....dto.passDTO import PassDTO, PassesDTO
import json


class FirebasePassDAO(InterfacePassDAO):

    def __init__(self, collection):
        self.collection = collection

    def _doc_to_dto(self, doc):
        d = doc.to_dict()
        p = PassDTO()
        p.set_id(doc.id)
        p.set_event_id(d.get("event_id", ""))
        p.set_name(d.get("name", ""))
        p.set_price(d.get("price", 0.0))
        p.set_services(d.get("services", []))
        p.set_description(d.get("description", ""))
        return p

    def get_passes_by_event(self, event_id):
        passes = PassesDTO()
        try:
            query = self.collection.where("event_id", "==", event_id).stream()
            for doc in query:
                passes.insertPass(self._doc_to_dto(doc).passdto_to_dict())
        except Exception as e:
            print(e)
        return passes.passlist_to_json()

    def get_pass(self, pass_id):
        p = PassDTO()
        try:
            doc = self.collection.document(pass_id).get()
            if doc.exists:
                p = self._doc_to_dto(doc)
        except Exception as e:
            print(e)
        return json.dumps(p.passdto_to_dict())
