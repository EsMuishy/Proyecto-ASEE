# dao/memory/memoryDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .memoryDAO import MemoryEventRefDAO, MemoryOutboxDAO, MemoryPassDAO, MemoryTicketDAO


class MemoryDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs con datos en memoria (modo demo, sin Firebase)."""

    def getPassDAO(self):
        return MemoryPassDAO()

    def getTicketDAO(self):
        return MemoryTicketDAO()

    def getEventRefDAO(self):
        return MemoryEventRefDAO()

    def getOutboxDAO(self):
        return MemoryOutboxDAO()
