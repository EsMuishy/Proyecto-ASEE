from abc import ABC, abstractmethod


class InterfaceDAOFactory(ABC):
    """
    Contrato de la Abstract Factory de DAOs de C7.
      - MemoryDAOFactory   -> datos de prueba en memoria (modo demo)
      - FirebaseDAOFactory -> Firestore
    """

    @abstractmethod
    def getStatsDAO(self):
        pass

    @abstractmethod
    def getAffinityDAO(self):
        pass

    @abstractmethod
    def getIngestDAO(self):
        pass
