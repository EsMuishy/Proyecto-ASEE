# dao/memory/memoryDAO.py
"""DAOs de C5 con datos en memoria. Devuelven los modelos generados (DTO)."""
import copy

from ..conversion import a_pass, a_ticket
from ..interfaceEventRefDAO import InterfaceEventRefDAO
from ..interfaceOutboxDAO import InterfaceOutboxDAO
from ..interfacePassDAO import InterfacePassDAO
from ..interfaceTicketDAO import InterfaceTicketDAO
from . import memory_store as store


def _pass(pass_id):
    return a_pass(pass_id, store.PASSES[pass_id], store.SHARDS.get(pass_id, {}))


class MemoryPassDAO(InterfacePassDAO):

    def get_passes(self, event_id=None):
        return [_pass(i) for i, p in store.PASSES.items() if event_id is None or p["event_id"] == event_id]

    def get_pass(self, pass_id):
        return _pass(pass_id) if pass_id in store.PASSES else None

    def get_shards(self, pass_id):
        return copy.deepcopy(store.SHARDS.get(pass_id, {}))

    def create_pass(self, model_pass, cupos, eventos):
        nuevos = eventos(model_pass, 1)
        store.PASSES[model_pass.pass_id] = {**model_pass.model_dump(mode="json", exclude={"available"}), "version": 1}
        store.SHARDS[model_pass.pass_id] = {str(n): {"quota": q, "sold": 0} for n, q in enumerate(cupos)}
        store.OUTBOX.extend(nuevos)

    def update_pass(self, pass_id, preparar, eventos):
        if pass_id not in store.PASSES:
            return None
        cambios, cupos = preparar(_pass(pass_id), self.get_shards(pass_id))
        datos = store.PASSES[pass_id]
        datos.update(cambios)
        datos["version"] += 1
        for shard_id, quota in (cupos or {}).items():
            store.SHARDS[pass_id][shard_id]["quota"] = quota
        model_pass = _pass(pass_id)
        store.OUTBOX.extend(eventos(model_pass, datos["version"]))
        return model_pass


class MemoryTicketDAO(InterfaceTicketDAO):

    def get_tickets(self, user_id=None, status=None):
        return [a_ticket(i, t) for i, t in store.TICKETS.items()
                if (user_id is None or t["user_id"] == user_id) and (status is None or t["status"] == status)]

    def get_ticket(self, ticket_id):
        datos = store.TICKETS.get(ticket_id)
        return a_ticket(ticket_id, datos) if datos else None

    def get_cancellation_requested_at(self, ticket_id):
        return (store.TICKETS.get(ticket_id) or {}).get("cancellation_requested_at") or ""

    def buy_in_shard(self, pass_id, shard_id, preparar):
        shard = store.SHARDS[pass_id][shard_id]
        if shard["sold"] >= shard["quota"]:
            return None
        ticket, eventos = preparar(shard_id)
        shard["sold"] += 1
        store.TICKETS[ticket.ticket_id] = {**ticket.model_dump(mode="json"), "version": 1}
        store.OUTBOX.extend(eventos)
        return ticket

    def update_ticket(self, ticket_id, preparar):
        datos = store.TICKETS.get(ticket_id)
        if datos is None:
            return None
        cambios, devolver_plaza, eventos = preparar(a_ticket(ticket_id, datos))
        datos.update(cambios)
        datos["version"] += 1
        shard = store.SHARDS.get(datos["pass_id"], {}).get(str(datos.get("shard_id")))
        if devolver_plaza and shard is not None:
            shard["sold"] = max(shard["sold"] - 1, 0)
        ticket = a_ticket(ticket_id, datos)
        store.OUTBOX.extend(eventos(ticket, datos["version"]))
        return ticket


class MemoryEventRefDAO(InterfaceEventRefDAO):

    def get_event(self, event_id):
        return copy.deepcopy(store.EVENT_REFS.get(event_id))

    def get_events(self):
        return copy.deepcopy(store.EVENT_REFS)

    def save_if_newer(self, event_id, datos, version):
        guardado = store.EVENT_REFS.get(event_id)
        if guardado is not None and version <= guardado["version"]:
            return False, None
        store.EVENT_REFS[event_id] = {**(guardado or {}), **datos, "event_id": event_id, "version": version}
        return True, (guardado or {}).get("name")


class MemoryOutboxDAO(InterfaceOutboxDAO):

    def get_events(self):
        return list(store.OUTBOX)

    def get_pending(self):
        return [e for e in store.OUTBOX if not e.get("published_at")]

    def mark_published(self, event_uuid, published_at):
        for evento in store.OUTBOX:
            if evento["event_uuid"] == event_uuid:
                evento["published_at"] = published_at
