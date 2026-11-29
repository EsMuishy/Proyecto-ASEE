from abc import ABC, abstractmethod


class InterfaceTicketDAO(ABC):

    @abstractmethod
    def get_tickets_by_user(self, user_id):
        pass

    @abstractmethod
    def get_ticket(self, ticket_id):
        pass

    @abstractmethod
    def get_all_tickets(self):
        """Todas las entradas (uso interno: estadisticas del admin)."""
        pass

    @abstractmethod
    def create_ticket(self, ticket_dto):
        pass

    @abstractmethod
    def request_cancellation(self, ticket_id, user_id):
        pass

    @abstractmethod
    def get_cancellation_requests(self):
        pass

    @abstractmethod
    def resolve_cancellation(self, ticket_id, approve):
        pass
