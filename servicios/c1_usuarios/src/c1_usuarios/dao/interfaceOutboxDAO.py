from abc import ABC, abstractmethod


class InterfaceOutboxDAO(ABC):
    """
    outbox_c1 (ADR-13): eventos de dominio que publica C1 (EV-01, EV-02, EV-16). Los escribe el
    UserDAO junto con el cambio; el publicador (impl/publicador.py) los entrega.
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
