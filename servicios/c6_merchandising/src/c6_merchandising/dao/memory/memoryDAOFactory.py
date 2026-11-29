# dao/memory/memoryDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .memoryDAO import MemoryMerchDAO, MemoryOrderDAO, MemoryOutboxDAO


class MemoryDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs con datos en memoria (modo demo, sin Firebase)."""

    def getMerchDAO(self):
        return MemoryMerchDAO()

    def getOrderDAO(self):
        return MemoryOrderDAO()

    def getOutboxDAO(self):
        return MemoryOutboxDAO()
