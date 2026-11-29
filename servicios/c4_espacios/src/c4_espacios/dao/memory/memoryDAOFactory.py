# dao/memory/memoryDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .memoryDAO import MemoryEventRefDAO, MemoryOutboxDAO, MemoryRentalDAO, MemorySpaceDAO


class MemoryDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs con datos en memoria (modo demo, sin Firebase)."""

    def getSpaceDAO(self):
        return MemorySpaceDAO()

    def getRentalDAO(self):
        return MemoryRentalDAO()

    def getEventRefDAO(self):
        return MemoryEventRefDAO()

    def getOutboxDAO(self):
        return MemoryOutboxDAO()
