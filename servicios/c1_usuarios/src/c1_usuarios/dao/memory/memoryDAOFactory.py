# dao/memory/memoryDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .memoryDAO import MemoryAuthDAO, MemoryOutboxDAO, MemoryPaymentMethodDAO, MemoryPhotoDAO, MemoryUserDAO


class MemoryDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs con datos en memoria (modo demo, sin Firebase)."""

    def getUserDAO(self):
        return MemoryUserDAO()

    def getPaymentMethodDAO(self):
        return MemoryPaymentMethodDAO()

    def getOutboxDAO(self):
        return MemoryOutboxDAO()

    def getAuthDAO(self):
        return MemoryAuthDAO()

    def getPhotoDAO(self):
        return MemoryPhotoDAO()
