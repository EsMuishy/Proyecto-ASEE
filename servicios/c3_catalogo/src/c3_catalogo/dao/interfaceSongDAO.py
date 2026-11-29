from abc import ABC, abstractmethod


class InterfaceSongDAO(ABC):
    """Canciones. Cada cancion pertenece a un artista (RN-C3-01)."""

    @abstractmethod
    def get_songs(self):
        """Todas las canciones, como lista de Song."""

    @abstractmethod
    def get_songs_by_artist(self, artist_id):
        pass

    @abstractmethod
    def get_song(self, song_id):
        """Song o None si no existe."""

    @abstractmethod
    def create_song(self, song):
        pass

    @abstractmethod
    def update_song(self, song_id, cambios):
        """Aplica el dict de cambios y devuelve la Song actualizada."""

    @abstractmethod
    def delete_song(self, song_id):
        pass
