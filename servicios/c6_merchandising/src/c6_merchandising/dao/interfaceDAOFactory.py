from abc import ABC, abstractmethod


class InterfaceDAOFactory(ABC):
    """
    Contrato de la Abstract Factory de DAOs de C6.
      - MemoryDAOFactory   -> datos de prueba en memoria (modo demo)
      - FirebaseDAOFactory -> Firestore (colecciones merch, merch_orders y outbox_c6)
    """

    @abstractmethod
    def getMerchDAO(self):
        pass

    @abstractmethod
    def getOrderDAO(self):
        pass

    @abstractmethod
    def getOutboxDAO(self):
        pass
