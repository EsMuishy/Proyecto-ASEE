from abc import ABC, abstractmethod


class InterfaceArtistDAO(ABC):

    @abstractmethod
    def get_artists(self):
        pass

    @abstractmethod
    def get_artist(self, artist_id):
        pass

    @abstractmethod
    def get_artists_by_event(self, event_id):
        pass
