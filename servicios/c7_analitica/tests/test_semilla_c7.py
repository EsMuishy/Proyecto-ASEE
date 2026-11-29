"""La semilla del emulador (dao/firebase/semilla.py, Práctica 3) deja en Firestore los mismos datos
que el modo memoria: los DAO de Firebase devuelven lo mismo que los de memoria."""
import importlib

import pytest

from c7_analitica.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c7_analitica.dao.firebase.semilla import sembrar
from c7_analitica.dao.memory import memory_store
from c7_analitica.dao.memory.memoryDAOFactory import MemoryDAOFactory
from firestore_falso import ConectorFalso


@pytest.fixture
def factorias():
    importlib.reload(memory_store)          # los datos de prueba sin los cambios de otras pruebas
    conector = ConectorFalso()
    assert sembrar(conector) > 0
    return MemoryDAOFactory(), FirebaseDAOFactory(conector)


@pytest.mark.parametrize("metodo", ["get_all_event_sales", "get_all_space_stats", "get_all_merch_stats",
                                    "get_user_roles", "get_all_artist_stats"])
def test_estadisticas(factorias, metodo):
    memoria, firebase = factorias
    assert getattr(firebase.getStatsDAO(), metodo)() == getattr(memoria.getStatsDAO(), metodo)()


def test_ventas_de_un_evento(factorias):
    memoria, firebase = factorias
    for event_id in memory_store.DB["stats_event_sales"]:
        assert firebase.getStatsDAO().get_event_sales(event_id) == memoria.getStatsDAO().get_event_sales(event_id)
