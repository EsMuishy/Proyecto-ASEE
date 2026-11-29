from abc import ABC, abstractmethod


class InterfaceEventDAO(ABC):
    """Eventos (ediciones del festival). No se borran (RN-C2-07).

    Los cambios reciben una funcion que construye el sobre del evento de dominio: el DAO lo guarda
    en outbox_c2 en la misma transaccion que el cambio (ADR-13, RN-C2-09) y sube la version (ADR-17).
    """

    @abstractmethod
    def get_events(self):
        """Todos los eventos (cualquier estado), como lista de Event."""

    @abstractmethod
    def get_event(self, event_id):
        """Event o None si no existe."""

    @abstractmethod
    def create_event(self, event, evento):
        """Guarda un Event nuevo (version 1) y evento(event, 1). Devuelve el Event guardado."""

    @abstractmethod
    def update_event(self, event_id, preparar, evento):
        """Cambio de un evento en una sola transaccion.

        preparar(event_actual) -> dict de cambios (con los nombres de campo guardados: `date`...);
        puede lanzar ErrorApi para abortar sin escribir nada. Despues se incrementa la version y se
        guarda evento(antes, despues, version). Devuelve el Event nuevo, o None si no existe."""
