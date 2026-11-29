from abc import ABC, abstractmethod


class InterfacePaymentMethodDAO(ABC):
    """Metodos de pago tokenizados de cada usuario (nunca el numero de tarjeta)."""

    @abstractmethod
    def get_payment_methods(self, user_id):
        """Lista de PaymentMethod del usuario."""

    @abstractmethod
    def add_payment_method(self, user_id, payment_method):
        pass

    @abstractmethod
    def save_payment_methods(self, user_id, payment_methods):
        """Sustituye la lista completa (para cambiar el predeterminado o borrar)."""
