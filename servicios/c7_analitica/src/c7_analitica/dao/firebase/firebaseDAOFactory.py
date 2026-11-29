# dao/firebase/firebaseDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .firebaseConnector import FirebaseConnector
from .firebaseDAO import FirebaseAffinityDAO, FirebaseIngestDAO, FirebaseStatsDAO


class FirebaseDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs sobre Firestore. Las pruebas le pasan un conector falso."""

    def __init__(self, conector=None):
        self.conector = conector or FirebaseConnector()

    def getStatsDAO(self):
        return FirebaseStatsDAO(self.conector)

    def getAffinityDAO(self):
        return FirebaseAffinityDAO(self.conector)

    def getIngestDAO(self):
        return FirebaseIngestDAO(self.conector)
