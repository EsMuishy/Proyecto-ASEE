# model/dao/memory/memoryDAOFactory.py
from ...factory.interfaceDAOFactory import InterfaceDAOFactory
from .memoryDAO import (
    MemoryUserDAO, MemorySongDAO, MemoryMusicgenreDAO, MemoryArtistDAO,
    MemoryEventDAO, MemoryPassDAO, MemoryTicketDAO, MemorySpaceDAO,
    MemoryMerchDAO,
)


class MemoryDAOFactory(InterfaceDAOFactory):
    """
    Factory que devuelve DAOs con datos en memoria (modo DEMO, sin Firebase).
    Implementa el mismo contrato que FirebaseDAOFactory: el patron Factory
    permite cambiar la fuente de datos sin tocar el resto de la aplicacion.
    """

    def getUserDao(self):
        return MemoryUserDAO()

    def getSongsDAO(self):
        return MemorySongDAO()

    def getMusicgenreDAO(self):
        return MemoryMusicgenreDAO()

    def getArtistDAO(self):
        return MemoryArtistDAO()

    def getEventDAO(self):
        return MemoryEventDAO()

    def getPassDAO(self):
        return MemoryPassDAO()

    def getTicketDAO(self):
        return MemoryTicketDAO()

    def getSpaceDAO(self):
        return MemorySpaceDAO()

    def getMerchDAO(self):
        return MemoryMerchDAO()
