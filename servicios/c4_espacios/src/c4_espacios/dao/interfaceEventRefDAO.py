from abc import ABC, abstractmethod


class InterfaceEventRefDAO(ABC):
    """
    Replica event_refs (event_refs_c4 en Firestore) con los eventos de C2: event_id, name, date,
    end_date, location, status y version. La mantienen EV-17, EV-03 y EV-15 (ADR-10, ADR-16).
    """

    @abstractmethod
    def get_event(self, event_id):
        """dict con los datos del evento, o None si todavia no ha llegado."""

    @abstractmethod
    def get_events(self):
        """dict event_id -> datos del evento."""

    @abstractmethod
    def save_if_newer(self, event_id, datos, version):
        """Guarda los datos solo si version es mayor que la guardada (ADR-17).
        Devuelve (True, nombre anterior) si se ha aplicado, o (False, None) si se descarta."""
