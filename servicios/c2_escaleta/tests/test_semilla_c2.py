"""La semilla del emulador (dao/firebase/semilla.py, Práctica 3) deja en Firestore los mismos datos
que el modo memoria: los DAO de Firebase devuelven lo mismo que los de memoria."""
import importlib

import pytest

from c2_escaleta.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c2_escaleta.dao.firebase.semilla import sembrar
from c2_escaleta.dao.memory import memory_store
from c2_escaleta.dao.memory.memoryDAOFactory import MemoryDAOFactory
from firestore_falso import ConectorFalso


@pytest.fixture
def factorias():
    importlib.reload(memory_store)          # los datos de prueba sin los cambios de otras pruebas
    conector = ConectorFalso()
    assert sembrar(conector) > 0
    return MemoryDAOFactory(), FirebaseDAOFactory(conector)


def por_id(lista, campo):
    return sorted((x.model_dump() for x in lista), key=lambda x: x[campo])


def test_eventos(factorias):
    memoria, firebase = factorias
    assert por_id(firebase.getEventDAO().get_events(), "event_id") == \
        por_id(memoria.getEventDAO().get_events(), "event_id")


def test_actuaciones(factorias):
    memoria, firebase = factorias
    assert por_id(firebase.getSlotDAO().get_slots(), "slot_id") == \
        por_id(memoria.getSlotDAO().get_slots(), "slot_id")
    assert por_id(firebase.getSlotDAO().get_slots(event_id="event_brasil"), "slot_id") == \
        por_id(memoria.getSlotDAO().get_slots(event_id="event_brasil"), "slot_id")
