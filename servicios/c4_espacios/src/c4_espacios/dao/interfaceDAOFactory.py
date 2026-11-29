from abc import ABC, abstractmethod


class InterfaceDAOFactory(ABC):
    """
    Contrato de la Abstract Factory de DAOs de C4.
      - MemoryDAOFactory   -> datos de prueba en memoria (modo demo)
      - FirebaseDAOFactory -> Firestore (spaces, rentals, event_refs_c4 y outbox_c4)
    """

    @abstractmethod
    def getSpaceDAO(self):
        pass

    @abstractmethod
    def getRentalDAO(self):
        pass

    @abstractmethod
    def getEventRefDAO(self):
        pass

    @abstractmethod
    def getOutboxDAO(self):
        pass
