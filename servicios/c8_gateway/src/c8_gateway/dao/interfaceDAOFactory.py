from abc import ABC, abstractmethod


class InterfaceDAOFactory(ABC):
    """
    Contrato de la Abstract Factory de DAOs de C8.
      - MemoryDAOFactory   -> sesiones en memoria y tokens demo (modo demostracion)
      - FirebaseDAOFactory -> sesiones y revocaciones en Firestore, ID token reales de Firebase
    """

    @abstractmethod
    def getSessionDAO(self):
        pass

    @abstractmethod
    def getRevocationDAO(self):
        pass

    @abstractmethod
    def getAuthDAO(self):
        pass
