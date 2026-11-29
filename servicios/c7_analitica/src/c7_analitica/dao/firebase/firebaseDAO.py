# dao/firebase/firebaseDAO.py
"""
DAOs de C7 sobre Firebase. Colecciones (nombres en colecciones.py, campos en servicios/MODELO_DATOS.md):
  stats_event_sales, stats_spaces, stats_merch, stats_users, stats_artists, user_affinity, processed_events

La ingesta de un evento (RN-C7-02) es una sola transaccion de Firestore: lee processed_events/{uuid}, deja
que la logica lea lo que necesite a traves de una Vista, y despues escribe los cambios y la marca de
evento procesado (en Firestore todas las lecturas van antes que las escrituras).

processed_events.expires_at es un Timestamp: se configura una politica TTL de Firestore sobre ese campo
para que borre los documentos a los 30 dias.
"""
from datetime import datetime, timedelta, timezone

from ..colecciones import (PROCESSED_EVENTS, RETENCION_DIAS, ROLES_DOC, STATS_ARTISTS, STATS_EVENT_SALES,
                           STATS_MERCH, STATS_SPACES, STATS_USERS, USER_AFFINITY)
from ..interfaceAffinityDAO import InterfaceAffinityDAO
from ..interfaceIngestDAO import InterfaceIngestDAO
from ..interfaceStatsDAO import InterfaceStatsDAO
from ..unidad import Vista


def _todos(conector, coleccion, transaccion=None):
    return {doc.id: doc.to_dict() for doc in conector.coleccion(coleccion).stream(transaction=transaccion)}


def _como_fecha(valor):
    """Firestore devuelve las fechas como datetime con zona horaria."""
    return valor if valor.tzinfo else valor.replace(tzinfo=timezone.utc)


class FirebaseStatsDAO(InterfaceStatsDAO):

    def __init__(self, conector):
        self.conector = conector

    def get_event_sales(self, event_id):
        doc = self.conector.coleccion(STATS_EVENT_SALES).document(event_id).get()
        return doc.to_dict() if doc.exists else None

    def get_all_event_sales(self):
        return _todos(self.conector, STATS_EVENT_SALES)

    def get_all_space_stats(self):
        return _todos(self.conector, STATS_SPACES)

    def get_all_merch_stats(self):
        return _todos(self.conector, STATS_MERCH)

    def get_user_roles(self):
        doc = self.conector.coleccion(STATS_USERS).document(ROLES_DOC).get()
        return dict((doc.to_dict() or {}).get("by_role") or {}) if doc.exists else {}

    def get_all_artist_stats(self):
        return _todos(self.conector, STATS_ARTISTS)


class FirebaseAffinityDAO(InterfaceAffinityDAO):

    def __init__(self, conector):
        self.conector = conector

    def get_affinity(self, user_id):
        doc = self.conector.coleccion(USER_AFFINITY).document(user_id).get()
        return doc.to_dict() if doc.exists else None


class FirebaseIngestDAO(InterfaceIngestDAO):

    def __init__(self, conector):
        self.conector = conector

    def procesar(self, event_uuid, tipo, aplicar, ahora=None):
        ahora = ahora or datetime.now(timezone.utc)

        def ingesta(transaccion):
            ref_marca = self.conector.coleccion(PROCESSED_EVENTS).document(event_uuid)
            marca = ref_marca.get(transaction=transaccion)
            if marca.exists and _como_fecha(marca.to_dict()["expires_at"]) > ahora:
                return False

            def leer(coleccion, doc_id):
                doc = self.conector.coleccion(coleccion).document(doc_id).get(transaction=transaccion)
                return doc.to_dict() if doc.exists else None

            vista = Vista(leer, lambda coleccion: _todos(self.conector, coleccion, transaccion))
            aplicar(vista)                                # todas las lecturas, antes de escribir
            for (coleccion, doc_id), datos in vista.cambios.items():
                ref = self.conector.coleccion(coleccion).document(doc_id)
                if datos is None:
                    transaccion.delete(ref)
                else:
                    transaccion.set(ref, datos)
            transaccion.set(ref_marca, {"type": tipo, "processed_at": ahora,
                                        "expires_at": ahora + timedelta(days=RETENCION_DIAS)})
            return True
        return self.conector.transaccion(ingesta)
