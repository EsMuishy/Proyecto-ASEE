# dao/firebase/firebaseDAO.py
"""
DAOs de C2 sobre Firebase. Colecciones (servicios/MODELO_DATOS.md):
  events/{event_id}      eventos de PI + status, end_date y version (los anade migrar_firebase.py)
  slots/{slot_id}        actuaciones: event_id, stage_id, artist_id, artist_name, start, end, status, version
  outbox_c2/{event_uuid} EV-03, EV-04, EV-05, EV-15 y EV-17 pendientes de publicar (ADR-13)

En una transaccion de Firestore todas las lecturas van antes que las escrituras.
"""
from ..conversion import a_event, a_slot, doc_event, doc_slot
from ..interfaceEventDAO import InterfaceEventDAO
from ..interfaceOutboxDAO import InterfaceOutboxDAO
from ..interfaceSlotDAO import InterfaceSlotDAO

EVENTS = "events"
SLOTS = "slots"
OUTBOX = "outbox_c2"


def _guardar_evento(conector, transaccion, evento):
    transaccion.set(conector.coleccion(OUTBOX).document(evento["event_uuid"]), evento)


def _version(datos):
    return datos.get("version") or 1


class FirebaseEventDAO(InterfaceEventDAO):

    def __init__(self, conector):
        self.conector = conector

    def _ref(self, event_id):
        return self.conector.coleccion(EVENTS).document(event_id)

    def get_events(self):
        return [a_event(doc.id, doc.to_dict()) for doc in self.conector.coleccion(EVENTS).stream()]

    def get_event(self, event_id):
        doc = self._ref(event_id).get()
        return a_event(doc.id, doc.to_dict()) if doc.exists else None

    def create_event(self, event, evento):
        def alta(transaccion):
            transaccion.create(self._ref(event.event_id), {**doc_event(event), "version": 1})
            _guardar_evento(self.conector, transaccion, evento(event, 1))
            return a_event(event.event_id, {**doc_event(event), "version": 1})
        return self.conector.transaccion(alta)

    def update_event(self, event_id, preparar, evento):
        def cambio(transaccion):
            ref = self._ref(event_id)
            doc = ref.get(transaction=transaccion)
            if not doc.exists:
                return None
            datos = doc.to_dict()
            antes = a_event(event_id, datos)
            nuevos = {**preparar(antes), "version": _version(datos) + 1}
            transaccion.update(ref, nuevos)
            despues = a_event(event_id, {**datos, **nuevos})
            _guardar_evento(self.conector, transaccion, evento(antes, despues, nuevos["version"]))
            return despues
        return self.conector.transaccion(cambio)


class FirebaseSlotDAO(InterfaceSlotDAO):

    def __init__(self, conector):
        self.conector = conector

    def _ref(self, slot_id):
        return self.conector.coleccion(SLOTS).document(slot_id)

    def _consulta(self, campo, valor, transaccion=None):
        consulta = self.conector.coleccion(SLOTS).where(campo, "==", valor)
        return [a_slot(doc.id, doc.to_dict()) for doc in consulta.stream(transaction=transaccion)]

    def get_slots(self, event_id=None, artist_id=None):
        if event_id is not None:
            slots = self._consulta("event_id", event_id)
            return [s for s in slots if artist_id is None or s.artist_id == artist_id]
        if artist_id is not None:
            return self._consulta("artist_id", artist_id)
        return [a_slot(doc.id, doc.to_dict()) for doc in self.conector.coleccion(SLOTS).stream()]

    def get_slot(self, slot_id):
        doc = self._ref(slot_id).get()
        return a_slot(doc.id, doc.to_dict()) if doc.exists else None

    def create_slot(self, slot, comprobar, evento):
        def alta(transaccion):
            comprobar(self._consulta("stage_id", slot.stage_id, transaccion),
                      self._consulta("artist_id", slot.artist_id, transaccion))
            transaccion.create(self._ref(slot.slot_id), {**doc_slot(slot), "version": 1})
            _guardar_evento(self.conector, transaccion, evento(slot, 1))
            return a_slot(slot.slot_id, {**doc_slot(slot), "version": 1})
        return self.conector.transaccion(alta)

    def update_slot(self, slot_id, preparar, evento):
        def cambio(transaccion):
            ref = self._ref(slot_id)
            doc = ref.get(transaction=transaccion)
            if not doc.exists:
                return None
            datos = doc.to_dict()

            def vecinos(stage_id, artist_id):
                return ([s for s in self._consulta("stage_id", stage_id, transaccion) if s.slot_id != slot_id],
                        [s for s in self._consulta("artist_id", artist_id, transaccion) if s.slot_id != slot_id])

            cambios, extra = preparar(a_slot(slot_id, datos), vecinos)
            nuevos = {**cambios, "version": _version(datos) + 1}
            transaccion.update(ref, nuevos)
            despues = a_slot(slot_id, {**datos, **nuevos})
            _guardar_evento(self.conector, transaccion, evento(despues, nuevos["version"], extra))
            return despues
        return self.conector.transaccion(cambio)


class FirebaseOutboxDAO(InterfaceOutboxDAO):

    def __init__(self, conector):
        self.conector = conector

    def get_events(self):
        eventos = [doc.to_dict() for doc in self.conector.coleccion(OUTBOX).stream()]
        return sorted(eventos, key=lambda e: e["occurred_at"])

    def get_pending(self):
        # Firestore no permite buscar "sin el campo published_at": se filtra aqui (el outbox es pequeño).
        return [e for e in self.get_events() if not e.get("published_at")]

    def mark_published(self, event_uuid, published_at):
        self.conector.coleccion(OUTBOX).document(event_uuid).update({"published_at": published_at})
