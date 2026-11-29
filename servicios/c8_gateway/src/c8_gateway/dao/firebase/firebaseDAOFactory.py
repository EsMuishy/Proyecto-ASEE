# dao/firebase/firebaseDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .firebaseConnector import FirebaseConnector
from .firebaseDAO import FirebaseAuthDAO, FirebaseRevocationDAO, FirebaseSessionDAO


class FirebaseDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs sobre Firestore y Firebase Authentication. Las pruebas le pasan un conector falso."""

    def __init__(self, conector=None):
        self.conector = conector or FirebaseConnector()

    def getSessionDAO(self):
        return FirebaseSessionDAO(self.conector)

    def getRevocationDAO(self):
        return FirebaseRevocationDAO(self.conector)

    def getAuthDAO(self):
        return FirebaseAuthDAO(self.conector)
