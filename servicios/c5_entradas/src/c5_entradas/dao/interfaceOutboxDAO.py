from abc import ABC, abstractmethod


class InterfaceOutboxDAO(ABC):
    """
    outbox_c5 (ADR-13): EV-10, EV-11, EV-12 y EV-19. Los escriben los DAO de abonos y entradas
    en la misma transaccion que el cambio; el publicador (impl/publicador.py) los entrega.
    """

    @abstractmethod
    def get_events(self):
        """Eventos guardados, del mas antiguo al mas reciente."""

    @abstractmethod
    def get_pending(self):
        """Eventos que el publicador todavia no ha entregado a todos sus consumidores, del mas antiguo
        al mas reciente."""

    @abstractmethod
    def mark_published(self, event_uuid, published_at):
        """Marca el evento como entregado (published_at, ISO 8601). No se borra: queda como historial."""
