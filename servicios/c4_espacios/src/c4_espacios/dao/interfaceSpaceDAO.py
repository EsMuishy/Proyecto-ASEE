from abc import ABC, abstractmethod


class InterfaceSpaceDAO(ABC):
    """
    Coleccion spaces. Cada cambio incrementa la version del espacio (ADR-17), que no sale en la API.
    Los eventos de dominio se guardan en outbox_c4 en la misma transaccion que el cambio (ADR-13).
    El estado (free/requested/rented) es una proyeccion de rentals: lo cambia RentalDAO (RN-C4-05).
    """

    @abstractmethod
    def get_spaces(self, event_id=None):
        """Espacios (de un evento si se indica), como lista de Space."""

    @abstractmethod
    def get_space(self, space_id):
        """Space o None si no existe."""

    @abstractmethod
    def create_space(self, space, eventos):
        """Guarda un Space nuevo con version 1. `eventos(space, version)` devuelve los eventos."""

    @abstractmethod
    def update_space(self, space_id, comprobar, eventos):
        """Modifica un espacio en una transaccion. `comprobar(space)` recibe el espacio actual,
        lanza ErrorApi si no se puede cambiar y devuelve el dict de cambios; `eventos(space, version)`
        devuelve los eventos. Devuelve el Space actualizado o None si no existe."""

    @abstractmethod
    def set_event_name(self, event_id, name):
        """Actualiza la cache event_name de los espacios de un evento (memoria 5.4)."""
