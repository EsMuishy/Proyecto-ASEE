from abc import ABC, abstractmethod


class InterfaceDAOFactory(ABC):
    """
    Contrato de la Abstract Factory de DAOs de C5.
      - MemoryDAOFactory   -> datos de prueba en memoria (modo demo)
      - FirebaseDAOFactory -> Firestore (passes + shards, tickets, event_refs_c5 y outbox_c5)
    """

    @abstractmethod
    def getPassDAO(self):
        pass

    @abstractmethod
    def getTicketDAO(self):
        pass

    @abstractmethod
    def getEventRefDAO(self):
        pass

    @abstractmethod
    def getOutboxDAO(self):
        pass
