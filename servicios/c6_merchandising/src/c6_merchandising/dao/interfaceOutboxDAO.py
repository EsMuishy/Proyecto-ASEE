from abc import ABC, abstractmethod


class InterfaceOutboxDAO(ABC):
    """
    outbox_c6 (ADR-13): EV-13 PedidoRealizado y EV-14 StockAgotado. Los escriben los DAO de
    productos y pedidos en la misma transaccion que el cambio; el publicador (impl/publicador.py)
    los entrega.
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
