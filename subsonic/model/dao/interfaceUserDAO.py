from abc import ABC, abstractmethod


class InterfaceUserDAO(ABC):

    @abstractmethod
    def checking_user(self, token):
        pass

    @abstractmethod
    def get_user(self, user_id):
        pass

    @abstractmethod
    def create_user(self, user_dto):
        pass

    @abstractmethod
    def update_user(self, user_id, data):
        pass

    @abstractmethod
    def get_providers(self):
        pass

    @abstractmethod
    def get_all_users(self):
        pass
