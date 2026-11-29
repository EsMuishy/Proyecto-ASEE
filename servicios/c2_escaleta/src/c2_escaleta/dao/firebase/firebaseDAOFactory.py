# dao/firebase/firebaseDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .firebaseConnector import FirebaseConnector
from .firebaseDAO import FirebaseEventDAO, FirebaseOutboxDAO, FirebaseSlotDAO


class FirebaseDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs sobre Firestore. Las pruebas le pasan un conector falso."""

    def __init__(self, conector=None):
        self.conector = conector or FirebaseConnector()

    def getEventDAO(self):
        return FirebaseEventDAO(self.conector)

    def getSlotDAO(self):
        return FirebaseSlotDAO(self.conector)

    def getOutboxDAO(self):
        return FirebaseOutboxDAO(self.conector)
