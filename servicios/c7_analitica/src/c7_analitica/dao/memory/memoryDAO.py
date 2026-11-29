# dao/memory/memoryDAO.py
"""DAOs de C7 con datos en memoria."""
import copy
from datetime import datetime, timedelta, timezone

from ..colecciones import (PROCESSED_EVENTS, RETENCION_DIAS, ROLES_DOC, STATS_ARTISTS, STATS_EVENT_SALES,
                           STATS_MERCH, STATS_SPACES, STATS_USERS, USER_AFFINITY)
from ..interfaceAffinityDAO import InterfaceAffinityDAO
from ..interfaceIngestDAO import InterfaceIngestDAO
from ..interfaceStatsDAO import InterfaceStatsDAO
from ..unidad import Vista
from . import memory_store as store


def _todos(coleccion):
    return copy.deepcopy(store.DB[coleccion])


class MemoryStatsDAO(InterfaceStatsDAO):

    def get_event_sales(self, event_id):
        return copy.deepcopy(store.DB[STATS_EVENT_SALES].get(event_id))

    def get_all_event_sales(self):
        return _todos(STATS_EVENT_SALES)

    def get_all_space_stats(self):
        return _todos(STATS_SPACES)

    def get_all_merch_stats(self):
        return _todos(STATS_MERCH)

    def get_user_roles(self):
        return copy.deepcopy(store.DB[STATS_USERS].get(ROLES_DOC, {}).get("by_role", {}))

    def get_all_artist_stats(self):
        return _todos(STATS_ARTISTS)


class MemoryAffinityDAO(InterfaceAffinityDAO):

    def get_affinity(self, user_id):
        return copy.deepcopy(store.DB[USER_AFFINITY].get(user_id))


class MemoryIngestDAO(InterfaceIngestDAO):

    def procesar(self, event_uuid, tipo, aplicar, ahora=None):
        ahora = ahora or datetime.now(timezone.utc)
        marca = store.DB[PROCESSED_EVENTS].get(event_uuid)
        if marca is not None and marca["expires_at"] > ahora:
            return False
        vista = Vista(lambda col, doc_id: store.DB[col].get(doc_id), lambda col: store.DB[col])
        aplicar(vista)                                    # si lanza una excepcion no se ha escrito nada
        for (coleccion, doc_id), datos in vista.cambios.items():
            if datos is None:
                store.DB[coleccion].pop(doc_id, None)
            else:
                store.DB[coleccion][doc_id] = datos
        store.DB[PROCESSED_EVENTS][event_uuid] = {"type": tipo, "processed_at": ahora,
                                                  "expires_at": ahora + timedelta(days=RETENCION_DIAS)}
        return True
