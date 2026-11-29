# dao/memory/memoryDAO.py
"""DAOs de C2 con datos en memoria. Devuelven los modelos generados (DTO)."""
from ..conversion import a_event, a_slot, doc_event, doc_slot
from ..interfaceEventDAO import InterfaceEventDAO
from ..interfaceOutboxDAO import InterfaceOutboxDAO
from ..interfaceSlotDAO import InterfaceSlotDAO
from . import memory_store as store


def _event(event_id):
    return a_event(event_id, store.EVENTS[event_id])


def _slot(slot_id):
    return a_slot(slot_id, store.SLOTS[slot_id])


class MemoryEventDAO(InterfaceEventDAO):

    def get_events(self):
        return [_event(i) for i in store.EVENTS]

    def get_event(self, event_id):
        return _event(event_id) if event_id in store.EVENTS else None

    def create_event(self, event, evento):
        sobre = evento(event, 1)              # se prepara antes de escribir nada
        store.EVENTS[event.event_id] = {**doc_event(event), "version": 1}
        store.OUTBOX.append(sobre)
        return _event(event.event_id)

    def update_event(self, event_id, preparar, evento):
        if event_id not in store.EVENTS:
            return None
        antes = _event(event_id)
        cambios = preparar(antes)             # lanza ErrorApi antes de escribir
        datos = {**store.EVENTS[event_id], **cambios, "version": store.EVENTS[event_id]["version"] + 1}
        despues = a_event(event_id, datos)
        sobre = evento(antes, despues, datos["version"])
        store.EVENTS[event_id] = datos
        store.OUTBOX.append(sobre)
        return despues


class MemorySlotDAO(InterfaceSlotDAO):

    def get_slots(self, event_id=None, artist_id=None):
        return [_slot(i) for i, s in store.SLOTS.items()
                if (event_id is None or s["event_id"] == event_id)
                and (artist_id is None or s["artist_id"] == artist_id)]

    def get_slot(self, slot_id):
        return _slot(slot_id) if slot_id in store.SLOTS else None

    def create_slot(self, slot, comprobar, evento):
        comprobar(self.get_slots_de_escenario(slot.stage_id), self.get_slots(artist_id=slot.artist_id))
        sobre = evento(slot, 1)
        store.SLOTS[slot.slot_id] = {**doc_slot(slot), "version": 1}
        store.OUTBOX.append(sobre)
        return _slot(slot.slot_id)

    def update_slot(self, slot_id, preparar, evento):
        if slot_id not in store.SLOTS:
            return None
        antes = _slot(slot_id)

        def vecinos(stage_id, artist_id):
            return ([s for s in self.get_slots_de_escenario(stage_id) if s.slot_id != slot_id],
                    [s for s in self.get_slots(artist_id=artist_id) if s.slot_id != slot_id])

        cambios, extra = preparar(antes, vecinos)
        datos = {**store.SLOTS[slot_id], **cambios, "version": store.SLOTS[slot_id]["version"] + 1}
        despues = a_slot(slot_id, datos)
        sobre = evento(despues, datos["version"], extra)
        store.SLOTS[slot_id] = datos
        store.OUTBOX.append(sobre)
        return despues

    @staticmethod
    def get_slots_de_escenario(stage_id):
        return [_slot(i) for i, s in store.SLOTS.items() if s["stage_id"] == stage_id]


class MemoryOutboxDAO(InterfaceOutboxDAO):

    def get_events(self):
        return list(store.OUTBOX)

    def get_pending(self):
        return [e for e in store.OUTBOX if not e.get("published_at")]

    def mark_published(self, event_uuid, published_at):
        for evento in store.OUTBOX:
            if evento["event_uuid"] == event_uuid:
                evento["published_at"] = published_at
