# dao/memory/memoryDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .memoryDAO import MemoryEventDAO, MemoryOutboxDAO, MemorySlotDAO


class MemoryDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs con datos en memoria (modo demo, sin Firebase)."""

    def getEventDAO(self):
        return MemoryEventDAO()

    def getSlotDAO(self):
        return MemorySlotDAO()

    def getOutboxDAO(self):
        return MemoryOutboxDAO()
