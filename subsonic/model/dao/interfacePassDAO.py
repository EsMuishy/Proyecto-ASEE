from abc import ABC, abstractmethod


class InterfacePassDAO(ABC):

    @abstractmethod
    def get_passes_by_event(self, event_id):
        pass

    @abstractmethod
    def get_pass(self, pass_id):
        pass
