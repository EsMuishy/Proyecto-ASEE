from abc import ABC, abstractmethod


class InterfaceDAOFactory(ABC):
    """
    Contrato de la Abstract Factory de DAOs de C1.
      - MemoryDAOFactory   -> datos de prueba en memoria (modo demo)
      - FirebaseDAOFactory -> Firestore, Firebase Authentication y Firebase Storage
    """

    @abstractmethod
    def getUserDAO(self):
        pass

    @abstractmethod
    def getPaymentMethodDAO(self):
        pass

    @abstractmethod
    def getOutboxDAO(self):
        pass

    @abstractmethod
    def getAuthDAO(self):
        pass

    @abstractmethod
    def getPhotoDAO(self):
        pass
