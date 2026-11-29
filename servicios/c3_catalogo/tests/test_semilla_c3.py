"""La semilla del emulador (dao/firebase/semilla.py, Práctica 3) deja en Firestore los mismos datos
que el modo memoria: los DAO de Firebase devuelven lo mismo que los de memoria."""
import importlib

import pytest

from c3_catalogo.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c3_catalogo.dao.firebase.semilla import sembrar
from c3_catalogo.dao.memory import memory_store
from c3_catalogo.dao.memory.memoryDAOFactory import MemoryDAOFactory
from firestore_falso import ConectorFalso


@pytest.fixture
def factorias():
    importlib.reload(memory_store)          # los datos de prueba sin los cambios de otras pruebas
    conector = ConectorFalso()
    assert sembrar(conector) > 0
    return MemoryDAOFactory(), FirebaseDAOFactory(conector)


def por_id(lista, campo):
    """Lista de modelos -> dicts ordenados. "" y None cuentan igual: el DAO de Firebase lee los ""
    de PI como None y el de memoria los deja como estan."""
    limpios = ({k: (None if v == "" else v) for k, v in x.model_dump().items()} for x in lista)
    return sorted(limpios, key=lambda x: x[campo])


def test_generos(factorias):
    memoria, firebase = factorias
    assert por_id(firebase.getGenreDAO().get_genres(), "genre_id") == \
        por_id(memoria.getGenreDAO().get_genres(), "genre_id")


def test_artistas(factorias):
    memoria, firebase = factorias
    assert por_id(firebase.getArtistDAO().get_artists(), "artist_id") == \
        por_id(memoria.getArtistDAO().get_artists(), "artist_id")


def test_canciones(factorias):
    memoria, firebase = factorias
    assert por_id(firebase.getSongDAO().get_songs(), "song_id") == \
        por_id(memoria.getSongDAO().get_songs(), "song_id")


def test_actuaciones_de_cada_artista(factorias):
    memoria, firebase = factorias
    for artist_id in memory_store.ARTISTS:
        assert firebase.getArtistSlotDAO().get_slots(artist_id) == memoria.getArtistSlotDAO().get_slots(artist_id)
