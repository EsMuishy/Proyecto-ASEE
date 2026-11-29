# model/dao/firebase/firebaseDAOFactory.py
from ...factory.interfaceDAOFactory import InterfaceDAOFactory
from .collection.firebaseUserDAO import FirebaseUserDAO
from .collection.firebaseSongsDAO import FirebaseSongDAO
from .collection.firebaseMusicgenreDAO import FirebaseMusicgenreDAO
from .collection.firebaseArtistDAO import FirebaseArtistDAO
from .collection.firebaseEventDAO import FirebaseEventDAO
from .collection.firebasePassDAO import FirebasePassDAO
from .collection.firebaseTicketDAO import FirebaseTicketDAO
from .collection.firebaseSpaceDAO import FirebaseSpaceDAO
from .collection.firebaseMerchDAO import FirebaseMerchDAO
from .firebaseConnector import FirebaseConnector


class FirebaseDAOFactory(InterfaceDAOFactory):
    """Factory concreta: crea DAOs que leen/escriben en Firestore."""

    def __init__(self):
        self.connector = FirebaseConnector()
        if self.connector.get_db() is None:
            # Sin conexion no tiene sentido seguir: el Model caera a memoria.
            raise RuntimeError("No se pudo conectar con Firestore")
        # Carga automatica de datos de prueba solo si las colecciones
        # estan vacias (idempotente: no duplica ni borra datos reales).
        try:
            from .auto_seed import seed_if_empty
            seed_if_empty(self.connector)
        except Exception as e:
            print("[auto-seed] omitido:", e)

    def getUserDao(self):
        return FirebaseUserDAO(self.connector.get_user_collection(), self.connector)

    def getSongsDAO(self):
        return FirebaseSongDAO(self.connector.get_songs_collection())

    def getMusicgenreDAO(self):
        return FirebaseMusicgenreDAO(self.connector.get_musicgenre_collection())

    def getArtistDAO(self):
        return FirebaseArtistDAO(self.connector.get_artist_collection())

    def getEventDAO(self):
        return FirebaseEventDAO(self.connector.get_event_collection())

    def getPassDAO(self):
        return FirebasePassDAO(self.connector.get_pass_collection())

    def getTicketDAO(self):
        return FirebaseTicketDAO(self.connector.get_ticket_collection())

    def getSpaceDAO(self):
        return FirebaseSpaceDAO(self.connector.get_space_collection())

    def getMerchDAO(self):
        return FirebaseMerchDAO(
            self.connector.get_merch_collection(),
            self.connector.get_merch_orders_collection())
