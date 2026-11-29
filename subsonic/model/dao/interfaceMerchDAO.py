from abc import ABC, abstractmethod


class InterfaceMerchDAO(ABC):

    @abstractmethod
    def get_merch(self):
        pass

    @abstractmethod
    def get_merch_item(self, merch_id):
        pass

    @abstractmethod
    def buy_merch(self, order_dto):
        pass

    @abstractmethod
    def get_orders_by_user(self, user_id):
        pass

    @abstractmethod
    def get_all_orders(self):
        """Todos los pedidos de merch (uso interno: estadisticas del admin)."""
        pass
