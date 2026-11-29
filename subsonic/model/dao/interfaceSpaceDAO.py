from abc import ABC, abstractmethod


class InterfaceSpaceDAO(ABC):

    @abstractmethod
    def get_spaces(self):
        pass

    @abstractmethod
    def get_space(self, space_id):
        pass

    @abstractmethod
    def search_spaces(self, space_type, max_size, location, max_price):
        pass

    @abstractmethod
    def request_rental(self, space_id, provider_id):
        pass

    @abstractmethod
    def get_spaces_by_provider(self, provider_id):
        pass

    @abstractmethod
    def get_rental_requests(self):
        pass

    @abstractmethod
    def resolve_rental(self, space_id, approve):
        pass
