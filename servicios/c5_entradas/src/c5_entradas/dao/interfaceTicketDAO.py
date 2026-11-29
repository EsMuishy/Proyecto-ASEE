from abc import ABC, abstractmethod


class InterfaceTicketDAO(ABC):
    """
    Coleccion tickets. Cada cambio incrementa la version de la entrada (ADR-17) y guarda su evento
    en outbox_c5 en la misma transaccion (ADR-13).
    """

    @abstractmethod
    def get_tickets(self, user_id=None, status=None):
        """Entradas (filtradas por comprador y/o estado), como lista de Ticket."""

    @abstractmethod
    def get_ticket(self, ticket_id):
        """Ticket o None si no existe."""

    @abstractmethod
    def get_cancellation_requested_at(self, ticket_id):
        """Instante (texto ISO) en que se pidio la cancelacion, para ordenar las pendientes."""

    @abstractmethod
    def buy_in_shard(self, pass_id, shard_id, preparar):
        """Venta en UNA transaccion sobre el fragmento (RN-C5-05, ADR-18): lee su sold, comprueba
        sold < quota, lo incrementa, guarda la entrada y sus eventos.
        `preparar(shard_id)` devuelve (Ticket, eventos). Devuelve el Ticket, o None si el
        fragmento ya estaba lleno (entonces no escribe nada y se prueba otro)."""

    @abstractmethod
    def update_ticket(self, ticket_id, preparar):
        """Cambia una entrada en una transaccion. `preparar(ticket)` lanza ErrorApi si no se puede
        y devuelve (cambios, devolver_plaza, eventos(ticket, version)). Si devolver_plaza es True,
        decrementa el sold del fragmento de la entrada (shard_id) en la misma transaccion (RN-C5-04).
        Devuelve el Ticket actualizado o None si no existe."""
