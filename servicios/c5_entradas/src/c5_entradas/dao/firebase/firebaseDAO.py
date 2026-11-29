# dao/firebase/firebaseDAO.py
"""
DAOs de C5 sobre Firebase. Colecciones (servicios/MODELO_DATOS.md):
  passes/{pass_id}                    abonos de PI + quota y version
  passes/{pass_id}/shards/{0..19}     {quota, sold}: el cupo repartido en fragmentos (ADR-18)
  tickets/{ticket_id}                 entradas de PI + event_date, shard_id, qr_code y version
  event_refs_c5/{event_id}            replica de los eventos de C2 (la del YAML se llama event_refs)
  outbox_c5/{event_uuid}              EV-10, EV-11, EV-12 y EV-19 pendientes de publicar (ADR-13)

En una transaccion de Firestore todas las lecturas van antes que las escrituras.
"""
from datetime import datetime, timezone

from ..conversion import a_pass, a_ticket
from ..interfaceEventRefDAO import InterfaceEventRefDAO
from ..interfaceOutboxDAO import InterfaceOutboxDAO
from ..interfacePassDAO import InterfacePassDAO
from ..interfaceTicketDAO import InterfaceTicketDAO

PASSES = "passes"
SHARDS = "shards"
TICKETS = "tickets"
EVENT_REFS = "event_refs_c5"
OUTBOX = "outbox_c5"


def _guardar_eventos(conector, transaccion, eventos):
    for evento in eventos:
        transaccion.set(conector.coleccion(OUTBOX).document(evento["event_uuid"]), evento)


def _version(datos):
    return datos.get("version") or 1


def _leer_shards(coleccion, transaccion=None):
    docs = coleccion.stream(transaction=transaccion) if transaccion is not None else coleccion.stream()
    return {doc.id: doc.to_dict() for doc in docs}


class FirebasePassDAO(InterfacePassDAO):

    def __init__(self, conector):
        self.conector = conector

    def _ref(self, pass_id):
        return self.conector.coleccion(PASSES).document(pass_id)

    def get_passes(self, event_id=None):
        consulta = self.conector.coleccion(PASSES)
        if event_id is not None:
            consulta = consulta.where("event_id", "==", event_id)
        return [a_pass(doc.id, doc.to_dict(), _leer_shards(doc.reference.collection(SHARDS)))
                for doc in consulta.stream()]

    def get_pass(self, pass_id):
        doc = self._ref(pass_id).get()
        if not doc.exists:
            return None
        return a_pass(doc.id, doc.to_dict(), self.get_shards(pass_id))

    def get_shards(self, pass_id):
        return _leer_shards(self._ref(pass_id).collection(SHARDS))

    def create_pass(self, model_pass, cupos, eventos):
        lote = self.conector.lote()       # solo escrituras: un lote ya es atomico
        ref = self._ref(model_pass.pass_id)
        lote.create(ref, {**model_pass.model_dump(mode="json", exclude={"available"}), "version": 1})
        for n, quota in enumerate(cupos):
            lote.set(ref.collection(SHARDS).document(str(n)), {"quota": quota, "sold": 0})
        for evento in eventos(model_pass, 1):
            lote.set(self.conector.coleccion(OUTBOX).document(evento["event_uuid"]), evento)
        lote.commit()

    def update_pass(self, pass_id, preparar, eventos):
        def cambio(transaccion):
            ref = self._ref(pass_id)
            doc = ref.get(transaction=transaccion)
            if not doc.exists:
                return None
            datos = doc.to_dict()
            shards = _leer_shards(ref.collection(SHARDS), transaccion)
            cambios, cupos = preparar(a_pass(pass_id, datos, shards), shards)
            nuevos = {**cambios, "version": _version(datos) + 1}
            transaccion.update(ref, nuevos)
            for shard_id, quota in (cupos or {}).items():
                transaccion.update(ref.collection(SHARDS).document(shard_id), {"quota": quota})
                shards[shard_id] = {**shards[shard_id], "quota": quota}
            model_pass = a_pass(pass_id, {**datos, **nuevos}, shards)
            _guardar_eventos(self.conector, transaccion, eventos(model_pass, nuevos["version"]))
            return model_pass
        return self.conector.transaccion(cambio)


class FirebaseTicketDAO(InterfaceTicketDAO):

    def __init__(self, conector):
        self.conector = conector

    def _ref(self, ticket_id):
        return self.conector.coleccion(TICKETS).document(ticket_id)

    def _ref_shard(self, pass_id, shard_id):
        return self.conector.coleccion(PASSES).document(pass_id).collection(SHARDS).document(str(shard_id))

    def get_tickets(self, user_id=None, status=None):
        consulta = self.conector.coleccion(TICKETS)
        if user_id is not None:
            consulta = consulta.where("user_id", "==", user_id)
        if status is not None:
            consulta = consulta.where("status", "==", status)
        return [a_ticket(doc.id, doc.to_dict()) for doc in consulta.stream()]

    def get_ticket(self, ticket_id):
        doc = self._ref(ticket_id).get()
        return a_ticket(doc.id, doc.to_dict()) if doc.exists else None

    def get_cancellation_requested_at(self, ticket_id):
        doc = self._ref(ticket_id).get()
        return (doc.to_dict() or {}).get("cancellation_requested_at") or "" if doc.exists else ""

    def buy_in_shard(self, pass_id, shard_id, preparar):
        def compra(transaccion):
            ref_shard = self._ref_shard(pass_id, shard_id)
            doc = ref_shard.get(transaction=transaccion)
            if not doc.exists:
                return None
            shard = doc.to_dict()
            if int(shard.get("sold") or 0) >= int(shard.get("quota") or 0):
                return None                    # se lleno entre medias: la logica prueba otro
            ticket, eventos = preparar(shard_id)
            transaccion.update(ref_shard, {"sold": int(shard.get("sold") or 0) + 1})
            transaccion.set(self._ref(ticket.ticket_id), {**ticket.model_dump(mode="json"), "version": 1})
            _guardar_eventos(self.conector, transaccion, eventos)
            return ticket
        return self.conector.transaccion(compra)

    def update_ticket(self, ticket_id, preparar):
        def cambio(transaccion):
            ref = self._ref(ticket_id)
            doc = ref.get(transaction=transaccion)
            if not doc.exists:
                return None
            datos = doc.to_dict()
            cambios, devolver_plaza, eventos = preparar(a_ticket(ticket_id, datos))
            ref_shard, shard = None, None
            if devolver_plaza and datos.get("shard_id") not in (None, ""):
                ref_shard = self._ref_shard(datos.get("pass_id") or "", datos["shard_id"])
                doc_shard = ref_shard.get(transaction=transaccion)
                shard = doc_shard.to_dict() if doc_shard.exists else None
            # A partir de aqui solo escrituras
            nuevos = {**cambios, "version": _version(datos) + 1}
            transaccion.update(ref, nuevos)
            if shard is not None:
                transaccion.update(ref_shard, {"sold": max(int(shard.get("sold") or 0) - 1, 0)})
            ticket = a_ticket(ticket_id, {**datos, **nuevos})
            _guardar_eventos(self.conector, transaccion, eventos(ticket, nuevos["version"]))
            return ticket
        return self.conector.transaccion(cambio)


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
