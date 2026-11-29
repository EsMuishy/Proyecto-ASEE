from abc import ABC, abstractmethod


class InterfaceDAOFactory(ABC):
    """
    Contrato de la Abstract Factory de DAOs de C2.
      - MemoryDAOFactory   -> datos de prueba en memoria (modo demo)
      - FirebaseDAOFactory -> Firestore
    """

    @abstractmethod
    def getEventDAO(self):
        pass

    @abstractmethod
    def getSlotDAO(self):
        pass

    @abstractmethod
    def getOutboxDAO(self):
        pass
