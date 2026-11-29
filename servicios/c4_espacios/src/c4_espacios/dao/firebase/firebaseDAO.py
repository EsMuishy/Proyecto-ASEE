# dao/firebase/firebaseDAO.py
"""
DAOs de C4 sobre Firebase. Colecciones (servicios/MODELO_DATOS.md):
  spaces/{space_id}             espacios de PI + capacity y version
  rentals/{rental_id}           solicitudes de alquiler (fuente de verdad, RN-C4-05)
  event_refs_c4/{event_id}      replica de los eventos de C2 (la del YAML se llama event_refs)
  outbox_c4/{event_uuid}        EV-07, EV-08, EV-09 y EV-18 pendientes de publicar (ADR-13)

En una transaccion de Firestore todas las lecturas van antes que las escrituras.
"""
from datetime import datetime, timezone

from ..conversion import a_documento, a_rental, a_space
from ..interfaceEventRefDAO import InterfaceEventRefDAO
from ..interfaceOutboxDAO import InterfaceOutboxDAO
from ..interfaceRentalDAO import InterfaceRentalDAO
from ..interfaceSpaceDAO import InterfaceSpaceDAO

SPACES = "spaces"
RENTALS = "rentals"
EVENT_REFS = "event_refs_c4"
OUTBOX = "outbox_c4"


def _guardar_eventos(conector, transaccion, eventos):
    for evento in eventos:
        transaccion.set(conector.coleccion(OUTBOX).document(evento["event_uuid"]), evento)


def _version(datos):
    return datos.get("version") or 1


class FirebaseSpaceDAO(InterfaceSpaceDAO):

    def __init__(self, conector):
        self.conector = conector

    def _ref(self, space_id):
        return self.conector.coleccion(SPACES).document(space_id)

    def get_spaces(self, event_id=None):
        consulta = self.conector.coleccion(SPACES)
        if event_id is not None:
            consulta = consulta.where("event_id", "==", event_id)
        return [a_space(doc.id, doc.to_dict()) for doc in consulta.stream()]

    def get_space(self, space_id):
        doc = self._ref(space_id).get()
        return a_space(doc.id, doc.to_dict()) if doc.exists else None

    def create_space(self, space, eventos):
        def alta(transaccion):
            transaccion.create(self._ref(space.space_id), {**a_documento(space), "version": 1})
            _guardar_eventos(self.conector, transaccion, eventos(space, 1))
        self.conector.transaccion(alta)

    def update_space(self, space_id, comprobar, eventos):
        def cambio(transaccion):
            ref = self._ref(space_id)
            doc = ref.get(transaction=transaccion)
            if not doc.exists:
                return None
            datos = doc.to_dict()
            cambios = comprobar(a_space(space_id, datos))
            nuevos = {**cambios, "version": _version(datos) + 1}
            transaccion.update(ref, nuevos)
            space = a_space(space_id, {**datos, **nuevos})
            _guardar_eventos(self.conector, transaccion, eventos(space, nuevos["version"]))
            return space
        return self.conector.transaccion(cambio)

    def set_event_name(self, event_id, name):
        lote = self.conector.lote()
        for doc in self.conector.coleccion(SPACES).where("event_id", "==", event_id).stream():
            lote.update(doc.reference, {"event_name": name})
        lote.commit()


class FirebaseRentalDAO(InterfaceRentalDAO):

    def __init__(self, conector):
        self.conector = conector

    def get_rentals(self, provider_id=None, status=None):
        consulta = self.conector.coleccion(RENTALS)
        if provider_id is not None:
            consulta = consulta.where("provider_id", "==", provider_id)
        if status is not None:
            consulta = consulta.where("status", "==", status)
        return [a_rental(doc.id, doc.to_dict()) for doc in consulta.stream()]

    def get_rental(self, rental_id):
        doc = self.conector.coleccion(RENTALS).document(rental_id).get()
        return a_rental(doc.id, doc.to_dict()) if doc.exists else None

    def request_rental(self, space_id, preparar):
        def solicitud(transaccion):
            ref_espacio = self.conector.coleccion(SPACES).document(space_id)
            doc = ref_espacio.get(transaction=transaccion)
            if not doc.exists:
                return None
            datos = doc.to_dict()
            rental, cambios, eventos = preparar(a_space(space_id, datos))
            transaccion.update(ref_espacio, {**cambios, "version": _version(datos) + 1})
            transaccion.set(self.conector.coleccion(RENTALS).document(rental.rental_id),
                            {**a_documento(rental), "version": 1})
            _guardar_eventos(self.conector, transaccion, eventos)
            return rental
        return self.conector.transaccion(solicitud)

    def resolve_rental(self, rental_id, preparar):
        def resolucion(transaccion):
            ref_rental = self.conector.coleccion(RENTALS).document(rental_id)
            doc_rental = ref_rental.get(transaction=transaccion)
            if not doc_rental.exists:
                return None
            datos_rental = doc_rental.to_dict()
            space_id = datos_rental.get("space_id") or ""
            ref_espacio = self.conector.coleccion(SPACES).document(space_id)
            doc_espacio = ref_espacio.get(transaction=transaccion)
            datos_espacio = doc_espacio.to_dict() if doc_espacio.exists else None
            space = a_space(space_id, datos_espacio) if datos_espacio is not None else None

            cambios_rental, cambios_espacio, eventos = preparar(a_rental(rental_id, datos_rental), space)
            nuevos_rental = {**cambios_rental, "version": _version(datos_rental) + 1}
            transaccion.update(ref_rental, nuevos_rental)
            if datos_espacio is not None:
                nuevos_espacio = {**cambios_espacio, "version": _version(datos_espacio) + 1}
                transaccion.update(ref_espacio, nuevos_espacio)
                space = a_space(space_id, {**datos_espacio, **nuevos_espacio})
            rental = a_rental(rental_id, {**datos_rental, **nuevos_rental})
            _guardar_eventos(self.conector, transaccion, eventos(rental, nuevos_rental["version"]))
            return rental, space
        return self.conector.transaccion(resolucion)


class FirebaseEventRefDAO(InterfaceEventRefDAO):

    def __init__(self, conector):
        self.conector = conector

    def get_event(self, event_id):
        doc = self.conector.coleccion(EVENT_REFS).document(event_id).get()
        return doc.to_dict() if doc.exists else None

    def get_events(self):
        return {doc.id: doc.to_dict() for doc in self.conector.coleccion(EVENT_REFS).stream()}

    def save_if_newer(self, event_id, datos, version):
        def guardar(transaccion):
            ref = self.conector.coleccion(EVENT_REFS).document(event_id)
            doc = ref.get(transaction=transaccion)
            guardado = doc.to_dict() if doc.exists else None
            if guardado is not None and version <= _version(guardado):
                return False, None
            transaccion.set(ref, {**datos, "event_id": event_id, "version": version,
                                  "updated_at": datetime.now(timezone.utc).isoformat()}, merge=True)
            return True, (guardado or {}).get("name")
        return self.conector.transaccion(guardar)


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
