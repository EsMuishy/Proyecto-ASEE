from abc import abstractmethod, ABC


class InterfaceDAOFactory(ABC):
    """
    Contrato de la Abstract Factory de DAOs.
    Hay dos implementaciones:
      - FirebaseDAOFactory  -> datos reales en Firestore
      - MemoryDAOFactory    -> datos de prueba en memoria (modo demo / sin conexion)
    El Model solo conoce esta interfaz, por eso puede cambiar de una a otra
    sin tocar nada mas.
    """

    @abstractmethod
    def getUserDao(self):
        pass

    @abstractmethod
    def getSongsDAO(self):
        pass

    @abstractmethod
    def getMusicgenreDAO(self):
        pass

    @abstractmethod
    def getArtistDAO(self):
        pass

    @abstractmethod
    def getEventDAO(self):
        pass

    @abstractmethod
    def getPassDAO(self):
        pass

    @abstractmethod
    def getTicketDAO(self):
        pass

    @abstractmethod
    def getSpaceDAO(self):
        pass

    @abstractmethod
    def getMerchDAO(self):
        pass
