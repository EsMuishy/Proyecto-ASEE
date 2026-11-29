from abc import ABC, abstractmethod


class InterfaceEventDAO(ABC):

    @abstractmethod
    def get_events(self):
        pass

    @abstractmethod
    def get_event(self, event_id):
        pass

    @abstractmethod
    def search_events(self, name, date_from, date_to):
        pass
