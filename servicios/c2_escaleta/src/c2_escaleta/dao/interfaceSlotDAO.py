from abc import ABC, abstractmethod


class InterfaceSlotDAO(ABC):
    """Actuaciones (slots) de la escaleta. No se borran: se cancelan (memoria 4.2).

    Las comprobaciones de solape (RN-C2-01 y RN-C2-02) se hacen dentro de la misma transaccion
    que la escritura, con los slots que el DAO lee en ese momento."""

    @abstractmethod
    def get_slots(self, event_id=None, artist_id=None):
        """Lista de Slot, filtrada por evento y/o artista (todos los estados)."""

    @abstractmethod
    def get_slot(self, slot_id):
        """Slot o None si no existe."""

    @abstractmethod
    def create_slot(self, slot, comprobar, evento):
        """Guarda un Slot nuevo (version 1) y evento(slot, 1).

        comprobar(en_el_escenario, del_artista): listas de Slot con el mismo escenario y con el mismo
        artista; lanza ErrorApi si hay solape. Devuelve el Slot guardado."""

    @abstractmethod
    def update_slot(self, slot_id, preparar, evento):
        """Cambio de un slot en una sola transaccion.

        preparar(slot_actual, vecinos) -> (cambios, extra). vecinos(stage_id, artist_id) devuelve
        (slots del escenario, slots del artista) sin incluir el propio slot. Puede lanzar ErrorApi.
        Despues se incrementa la version y se guarda evento(slot_nuevo, version, extra).
        Devuelve el Slot nuevo, o None si no existe."""
