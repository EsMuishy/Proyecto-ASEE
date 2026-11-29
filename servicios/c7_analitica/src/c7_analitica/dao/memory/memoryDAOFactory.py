# dao/memory/memoryDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .memoryDAO import MemoryAffinityDAO, MemoryIngestDAO, MemoryStatsDAO


class MemoryDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs con datos en memoria (modo demo, sin Firebase)."""

    def getStatsDAO(self):
        return MemoryStatsDAO()

    def getAffinityDAO(self):
        return MemoryAffinityDAO()

    def getIngestDAO(self):
        return MemoryIngestDAO()
