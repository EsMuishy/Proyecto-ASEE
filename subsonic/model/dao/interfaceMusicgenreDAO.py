from abc import ABC, abstractmethod


class InterfaceMusicgenreDAO(ABC):

    @abstractmethod
    def get_musicgenres(self):
        pass
