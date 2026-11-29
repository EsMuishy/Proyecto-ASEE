# dao/firebase/firebaseDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .firebaseConnector import FirebaseConnector
from .firebaseDAO import FirebaseEventRefDAO, FirebaseOutboxDAO, FirebasePassDAO, FirebaseTicketDAO


class FirebaseDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs sobre Firestore. Las pruebas le pasan un conector falso."""

    def __init__(self, conector=None):
        self.conector = conector or FirebaseConnector()

    def getPassDAO(self):
        return FirebasePassDAO(self.conector)

    def getTicketDAO(self):
        return FirebaseTicketDAO(self.conector)

    def getEventRefDAO(self):
        return FirebaseEventRefDAO(self.conector)

    def getOutboxDAO(self):
        return FirebaseOutboxDAO(self.conector)
