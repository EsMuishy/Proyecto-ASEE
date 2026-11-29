from abc import ABC, abstractmethod


class InterfaceArtistDAO(ABC):
    """Artistas del catalogo. Los artistas no se borran: se archivan (RN-C3-02).

    `evento` es una funcion evento(artist, version) que devuelve el sobre de EV-06: el DAO lo
    guarda en outbox_c3 en la misma transaccion que el cambio (ADR-13)."""

    @abstractmethod
    def get_artists(self):
        """Todos los artistas (activos y archivados), como lista de Artist."""

    @abstractmethod
    def get_artist(self, artist_id):
        """Artist o None si no existe."""

    @abstractmethod
    def create_artist(self, artist, evento):
        """Guarda un Artist nuevo (version 1) y su evento. Devuelve la version."""

    @abstractmethod
    def update_artist(self, artist_id, cambios, evento):
        """Aplica el dict de cambios, incrementa la version y guarda el evento.
        Devuelve (Artist, version), o None si el artista no existe."""
