from abc import ABC, abstractmethod


class InterfaceOrderDAO(ABC):
    """Coleccion merch_orders. Los pedidos no se modifican ni se borran."""

    @abstractmethod
    def get_orders(self, user_id=None, merch_id=None):
        """Pedidos (filtrados por usuario y/o producto), como lista de Order."""

    @abstractmethod
    def get_order(self, order_id):
        """Order o None si no existe."""

    @abstractmethod
    def place_order(self, merch_id, quantity, preparar):
        """Realiza un pedido en UNA transaccion (RN-C6-02): lee el producto, comprueba el stock,
        lo descuenta, guarda el pedido y sus eventos en outbox_c6.
        `preparar(item, version, stock_anterior)` recibe el producto ya con el stock descontado y
        devuelve (Order, [eventos]).
        Devuelve el Order guardado, None si el producto no existe, y lanza StockInsuficiente
        (de interfaceMerchDAO) si no hay unidades suficientes; en ambos casos no escribe nada."""
