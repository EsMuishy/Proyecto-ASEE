from abc import ABC, abstractmethod


class InterfaceDAOFactory(ABC):
    """
    Contrato de la Abstract Factory de DAOs de C3.
      - MemoryDAOFactory   -> datos de prueba en memoria (modo demo)
      - FirebaseDAOFactory -> Firestore
    """

    @abstractmethod
    def getArtistDAO(self):
        pass

    @abstractmethod
    def getSongDAO(self):
        pass

    @abstractmethod
    def getGenreDAO(self):
        pass

    @abstractmethod
    def getArtistSlotDAO(self):
        pass

    @abstractmethod
    def getOutboxDAO(self):
        pass
