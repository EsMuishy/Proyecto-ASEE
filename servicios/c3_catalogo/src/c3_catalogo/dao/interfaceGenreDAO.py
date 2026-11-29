from abc import ABC, abstractmethod


class InterfaceGenreDAO(ABC):

    @abstractmethod
    def get_genres(self):
        """Lista de Genre."""

    @abstractmethod
    def get_genre(self, genre_id):
        """Genre o None si no existe."""

    @abstractmethod
    def create_genre(self, genre):
        pass
