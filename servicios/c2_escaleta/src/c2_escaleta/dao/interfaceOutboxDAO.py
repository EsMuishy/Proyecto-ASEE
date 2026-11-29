from abc import ABC, abstractmethod


class InterfaceOutboxDAO(ABC):
    """
    outbox_c2 (ADR-13): los eventos de dominio que publica C2 (EV-03, EV-04, EV-05, EV-15 y EV-17).
    Los escriben los DAO de eventos y actuaciones en la misma transaccion que el cambio; un
    publicador los entrega despues.
    """

    @abstractmethod
    def get_events(self):
        """Eventos pendientes, del mas antiguo al mas nuevo."""

    @abstractmethod
    def get_pending(self):
        """Eventos que el publicador todavia no ha entregado a todos sus consumidores, del mas antiguo
        al mas reciente."""

    @abstractmethod
    def mark_published(self, event_uuid, published_at):
        """Marca el evento como entregado (published_at, ISO 8601). No se borra: queda como historial."""
