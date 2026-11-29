"""La semilla del emulador (dao/firebase/semilla.py, Práctica 3) deja en Firestore los mismos datos
que el modo memoria: los DAO de Firebase devuelven lo mismo que los de memoria."""
import importlib

import pytest

from c1_usuarios.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c1_usuarios.dao.firebase.semilla import sembrar
from c1_usuarios.dao.memory import memory_store
from c1_usuarios.dao.memory.memoryDAOFactory import MemoryDAOFactory
from firestore_falso import ConectorFalso


@pytest.fixture
def factorias():
    importlib.reload(memory_store)          # los datos de prueba sin los cambios de otras pruebas
    conector = ConectorFalso()
    assert sembrar(conector) > 0
    return MemoryDAOFactory(), FirebaseDAOFactory(conector)


def por_id(lista, campo):
    return sorted((x.model_dump() for x in lista), key=lambda x: x[campo])


def test_usuarios(factorias):
    memoria, firebase = factorias
    assert por_id(firebase.getUserDAO().get_users(), "user_id") == \
        por_id(memoria.getUserDAO().get_users(), "user_id")


def test_metodos_de_pago(factorias):
    memoria, firebase = factorias
    for user_id in memory_store.USERS:
        assert por_id(firebase.getPaymentMethodDAO().get_payment_methods(user_id), "payment_method_id") == \
            por_id(memoria.getPaymentMethodDAO().get_payment_methods(user_id), "payment_method_id")
