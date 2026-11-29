from abc import ABC, abstractmethod


class StockInsuficiente(Exception):
    """El cambio dejaria el stock en negativo (RN-C6-02). No se ha escrito nada."""

    def __init__(self, disponible):
        super().__init__(f"Stock insuficiente: quedan {disponible} unidades.")
        self.disponible = disponible


class InterfaceMerchDAO(ABC):
    """
    Coleccion merch. Cada cambio incrementa la version del producto (ADR-17), que no sale en la API.
    Si un cambio publica un evento de dominio, se guarda en outbox_c6 en la misma transaccion
    (ADR-13): o se guardan los dos o ninguno.
    """

    @abstractmethod
    def get_all_merch(self):
        """Todos los productos, como lista de MerchItem."""

    @abstractmethod
    def get_merch(self, merch_id):
        """MerchItem o None si no existe."""

    @abstractmethod
    def create_merch(self, item):
        """Guarda un MerchItem nuevo con version 1."""

    @abstractmethod
    def update_merch(self, merch_id, cambios):
        """Aplica el dict de cambios (sin stock), incrementa la version y devuelve el MerchItem
        (None si no existe)."""

    @abstractmethod
    def delete_merch(self, merch_id):
        """Borra el producto. Devuelve False si no existia."""

    @abstractmethod
    def adjust_stock(self, merch_id, delta, eventos):
        """Suma delta al stock en una transaccion. Devuelve el MerchItem actualizado (None si no
        existe) y lanza StockInsuficiente si quedaria negativo.
        `eventos(item, version, stock_anterior)` devuelve la lista de eventos a guardar."""
