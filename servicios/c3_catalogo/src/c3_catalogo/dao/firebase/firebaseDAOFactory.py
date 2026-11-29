# dao/firebase/firebaseDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .firebaseConnector import FirebaseConnector
from .firebaseDAO import (FirebaseArtistDAO, FirebaseArtistSlotDAO, FirebaseGenreDAO, FirebaseOutboxDAO,
                          FirebaseSongDAO)


class FirebaseDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs sobre Firestore. Las pruebas le pasan un conector falso."""

    def __init__(self, conector=None):
        self.conector = conector or FirebaseConnector()

    def getArtistDAO(self):
        return FirebaseArtistDAO(self.conector)

    def getSongDAO(self):
        return FirebaseSongDAO(self.conector)

    def getGenreDAO(self):
        return FirebaseGenreDAO(self.conector)

    def getArtistSlotDAO(self):
        return FirebaseArtistSlotDAO(self.conector)

    def getOutboxDAO(self):
        return FirebaseOutboxDAO(self.conector)
