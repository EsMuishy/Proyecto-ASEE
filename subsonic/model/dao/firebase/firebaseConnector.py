import os
from firebase_admin import credentials, firestore, initialize_app, auth


class FirebaseConnector:
    """
    Unico punto de contacto con Firebase (Firestore + Authentication).
    Lee la clave de servicio de model/dao/firebase/credentials.json.
    """
    firebase_app_initializated = False

    def __init__(self):
        self.db = None
        try:
            if not FirebaseConnector.firebase_app_initializated:
                cred_path = os.path.join(os.path.dirname(__file__), "credentials.json")
                self.credentials = credentials.Certificate(cred_path)
                initialize_app(self.credentials)
                FirebaseConnector.firebase_app_initializated = True
            self.db = firestore.client()
            print("Connection to Firebase Firestore initialized successfully.")
        except Exception as e:
            print("Error in connecting with db")
            print(e)

    def get_db(self):
        if self.db is None:
            print("Database connection is not initialized.")
        return self.db

    # --- Colecciones de Firestore ---
    def get_user_collection(self):
        return self.db.collection("users")

    def get_songs_collection(self):
        return self.db.collection("songs")

    def get_musicgenre_collection(self):
        return self.db.collection("musicgenre")

    def get_artist_collection(self):
        return self.db.collection("artists")

    def get_event_collection(self):
        return self.db.collection("events")

    def get_pass_collection(self):
        return self.db.collection("passes")

    def get_ticket_collection(self):
        return self.db.collection("tickets")

    def get_space_collection(self):
        return self.db.collection("spaces")

    def get_merch_collection(self):
        return self.db.collection("merch")

    def get_merch_orders_collection(self):
        return self.db.collection("merch_orders")

    # --- Auth ---
    def verify_token(self, token):
        return auth.verify_id_token(token)
