# dao/memory/memoryDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .memoryDAO import (MemoryArtistDAO, MemoryArtistSlotDAO, MemoryGenreDAO, MemoryOutboxDAO,
                        MemorySongDAO)


class MemoryDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs con datos en memoria (modo demo, sin Firebase)."""

    def getArtistDAO(self):
        return MemoryArtistDAO()

    def getSongDAO(self):
        return MemorySongDAO()

    def getGenreDAO(self):
        return MemoryGenreDAO()

    def getArtistSlotDAO(self):
        return MemoryArtistSlotDAO()

    def getOutboxDAO(self):
        return MemoryOutboxDAO()
