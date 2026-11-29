# dao/memory/memoryDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .memoryDAO import MemoryAuthDAO, MemoryRevocationDAO, MemorySessionDAO


class MemoryDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs con datos en memoria (modo demostracion, sin Firebase)."""

    def getSessionDAO(self):
        return MemorySessionDAO()

    def getRevocationDAO(self):
        return MemoryRevocationDAO()

    def getAuthDAO(self):
        return MemoryAuthDAO()
