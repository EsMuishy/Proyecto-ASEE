# dao/firebase/firebaseDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .firebaseConnector import FirebaseConnector
from .firebaseDAO import FirebaseMerchDAO, FirebaseOrderDAO, FirebaseOutboxDAO


class FirebaseDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs sobre Firestore. Las pruebas le pasan un conector falso."""

    def __init__(self, conector=None):
        self.conector = conector or FirebaseConnector()

    def getMerchDAO(self):
        return FirebaseMerchDAO(self.conector)

    def getOrderDAO(self):
        return FirebaseOrderDAO(self.conector)

    def getOutboxDAO(self):
        return FirebaseOutboxDAO(self.conector)
