from abc import ABC, abstractmethod


class InterfaceRentalDAO(ABC):
    """
    Coleccion rentals: la fuente de verdad del alquiler (RN-C4-05). La solicitud, el estado del
    espacio y el evento del outbox se escriben en la misma transaccion, asi que si dos proveedores
    piden a la vez el mismo espacio, Firestore repite la transaccion del segundo, que ya lo ve
    'requested' y recibe 409.
    """

    @abstractmethod
    def get_rentals(self, provider_id=None, status=None):
        """Solicitudes (filtradas por proveedor y/o estado), como lista de Rental."""

    @abstractmethod
    def get_rental(self, rental_id):
        """Rental o None si no existe."""

    @abstractmethod
    def request_rental(self, space_id, preparar):
        """Crea una solicitud. `preparar(space)` comprueba las reglas (lanza ErrorApi si no se
        cumplen) y devuelve (Rental, cambios del espacio, eventos). Devuelve el Rental, o None si
        el espacio no existe."""

    @abstractmethod
    def resolve_rental(self, rental_id, preparar):
        """Resuelve una solicitud. `preparar(rental, space)` comprueba las reglas y devuelve
        (cambios de la solicitud, cambios del espacio, eventos(rental, version)).
        Devuelve (Rental, Space) actualizados, o None si la solicitud no existe."""
