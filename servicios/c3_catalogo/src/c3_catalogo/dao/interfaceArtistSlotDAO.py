from abc import ABC, abstractmethod


class InterfaceArtistSlotDAO(ABC):
    """
    Replica local artist_slots (ADR-10): por cada artista, sus actuaciones en C2
    con el formato slot_id -> {status, version}. Se mantiene con EV-04 y EV-05 y
    sirve para decidir si un artista se puede archivar sin preguntar a C2.
    """

    @abstractmethod
    def get_slots(self, artist_id):
        """Dict slot_id -> {"status": ..., "version": ...} del artista."""

    @abstractmethod
    def save_slot_if_newer(self, artist_id, slot_id, status, version):
        """Guarda el estado del slot solo si version es mayor que la guardada (ADR-17).
        Devuelve True si lo ha guardado."""
