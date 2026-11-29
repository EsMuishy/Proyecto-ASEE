# dao/firebase/firebaseDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .firebaseConnector import FirebaseConnector
from .firebaseDAO import FirebaseEventRefDAO, FirebaseOutboxDAO, FirebaseRentalDAO, FirebaseSpaceDAO


class FirebaseDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs sobre Firestore. Las pruebas le pasan un conector falso."""

    def __init__(self, conector=None):
        self.conector = conector or FirebaseConnector()

    def getSpaceDAO(self):
        return FirebaseSpaceDAO(self.conector)

    def getRentalDAO(self):
        return FirebaseRentalDAO(self.conector)

    def getEventRefDAO(self):
        return FirebaseEventRefDAO(self.conector)

    def getOutboxDAO(self):
        return FirebaseOutboxDAO(self.conector)
