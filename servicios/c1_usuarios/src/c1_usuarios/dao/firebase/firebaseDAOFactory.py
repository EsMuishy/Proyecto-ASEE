# dao/firebase/firebaseDAOFactory.py
from ..interfaceDAOFactory import InterfaceDAOFactory
from .firebaseConnector import FirebaseConnector
from .firebaseDAO import (FirebaseAuthDAO, FirebaseOutboxDAO, FirebasePaymentMethodDAO, FirebasePhotoDAO,
                          FirebaseUserDAO)


class FirebaseDAOFactory(InterfaceDAOFactory):
    """Factory que devuelve DAOs sobre Firebase. Las pruebas le pasan un conector falso."""

    def __init__(self, conector=None):
        self.conector = conector or FirebaseConnector()

    def getUserDAO(self):
        return FirebaseUserDAO(self.conector)

    def getPaymentMethodDAO(self):
        return FirebasePaymentMethodDAO(self.conector)

    def getOutboxDAO(self):
        return FirebaseOutboxDAO(self.conector)

    def getAuthDAO(self):
        return FirebaseAuthDAO(self.conector)

    def getPhotoDAO(self):
        return FirebasePhotoDAO(self.conector)
