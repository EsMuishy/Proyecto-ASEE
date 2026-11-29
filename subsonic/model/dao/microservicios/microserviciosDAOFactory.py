# model/dao/microservicios/microserviciosDAOFactory.py
from ...factory.interfaceDAOFactory import InterfaceDAOFactory
from .microserviciosDAO import (
    MicroserviciosUserDAO, MicroserviciosSongDAO, MicroserviciosMusicgenreDAO, MicroserviciosArtistDAO,
    MicroserviciosEventDAO, MicroserviciosPassDAO, MicroserviciosTicketDAO, MicroserviciosSpaceDAO,
    MicroserviciosMerchDAO,
)


class MicroserviciosDAOFactory(InterfaceDAOFactory):
    """
    Factory que devuelve DAOs que leen y escriben en los microservicios
    entrando siempre por C8 (modo microservicios). Mismo contrato que
    FirebaseDAOFactory y MemoryDAOFactory.
    """

    def getUserDao(self):
        return MicroserviciosUserDAO()

    def getSongsDAO(self):
        return MicroserviciosSongDAO()

    def getMusicgenreDAO(self):
        return MicroserviciosMusicgenreDAO()

    def getArtistDAO(self):
        return MicroserviciosArtistDAO()

    def getEventDAO(self):
        return MicroserviciosEventDAO()

    def getPassDAO(self):
        return MicroserviciosPassDAO()

    def getTicketDAO(self):
        return MicroserviciosTicketDAO()

    def getSpaceDAO(self):
        return MicroserviciosSpaceDAO()

    def getMerchDAO(self):
        return MicroserviciosMerchDAO()
