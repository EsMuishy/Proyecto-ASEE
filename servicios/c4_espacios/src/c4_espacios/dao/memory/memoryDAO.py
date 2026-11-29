# dao/memory/memoryDAO.py
"""DAOs de C4 con datos en memoria. Devuelven los modelos generados (DTO)."""
import copy

from ..conversion import a_documento, a_rental, a_space
from ..interfaceEventRefDAO import InterfaceEventRefDAO
from ..interfaceOutboxDAO import InterfaceOutboxDAO
from ..interfaceRentalDAO import InterfaceRentalDAO
from ..interfaceSpaceDAO import InterfaceSpaceDAO
from . import memory_store as store


def _space(space_id):
    return a_space(space_id, store.SPACES[space_id])


class MemorySpaceDAO(InterfaceSpaceDAO):

    def get_spaces(self, event_id=None):
        return [a_space(i, s) for i, s in store.SPACES.items() if event_id is None or s["event_id"] == event_id]

    def get_space(self, space_id):
        return _space(space_id) if space_id in store.SPACES else None

    def create_space(self, space, eventos):
        nuevos = eventos(space, 1)            # se preparan antes de escribir nada
        store.SPACES[space.space_id] = {**a_documento(space), "version": 1}
        store.OUTBOX.extend(nuevos)

    def update_space(self, space_id, comprobar, eventos):
        if space_id not in store.SPACES:
            return None
        cambios = comprobar(_space(space_id))
        datos = store.SPACES[space_id]
        datos.update(cambios)
        datos["version"] += 1
        space = _space(space_id)
        store.OUTBOX.extend(eventos(space, datos["version"]))
        return space

    def set_event_name(self, event_id, name):
        for datos in store.SPACES.values():
            if datos["event_id"] == event_id:
                datos["event_name"] = name


class MemoryRentalDAO(InterfaceRentalDAO):

    def get_rentals(self, provider_id=None, status=None):
        return [a_rental(i, r) for i, r in store.RENTALS.items()
                if (provider_id is None or r["provider_id"] == provider_id)
                and (status is None or r["status"] == status)]

    def get_rental(self, rental_id):
        datos = store.RENTALS.get(rental_id)
        return a_rental(rental_id, datos) if datos else None

    def request_rental(self, space_id, preparar):
        if space_id not in store.SPACES:
            return None
        rental, cambios, eventos = preparar(_space(space_id))     # lanza ErrorApi antes de escribir
        espacio = store.SPACES[space_id]
        espacio.update(cambios)
        espacio["version"] += 1
        store.RENTALS[rental.rental_id] = {**a_documento(rental), "version": 1}
        store.OUTBOX.extend(eventos)
        return rental

    def resolve_rental(self, rental_id, preparar):
        datos = store.RENTALS.get(rental_id)
        if datos is None:
            return None
        space_id = datos["space_id"]
        espacio = store.SPACES.get(space_id)
        space = a_space(space_id, espacio) if espacio else None
        cambios_rental, cambios_espacio, eventos = preparar(a_rental(rental_id, datos), space)
        datos.update(cambios_rental)
        datos["version"] += 1
        if espacio is not None:
            espacio.update(cambios_espacio)
            espacio["version"] += 1
        rental = a_rental(rental_id, datos)
        store.OUTBOX.extend(eventos(rental, datos["version"]))
        return rental, (_space(space_id) if espacio is not None else None)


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
