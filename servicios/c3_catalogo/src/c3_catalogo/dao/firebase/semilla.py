# dao/firebase/semilla.py
"""
Carga en Firestore los datos de prueba del modo memoria (dao/memory/memory_store.py).

Solo se usa con el emulador de Firebase de docker-compose.yml (Práctica 3), que arranca vacío:
lo llama servicios/sembrar_emulador.py desde el contenedor "semilla". Nunca contra la base de
datos real de PI.

Los documentos se escriben con el mismo formato que los de PI (MODELO_DATOS.md), para que los
DAO de Firebase los lean igual que los reales: el género de artistas y canciones se guarda por su
nombre ("Techno") y el identificador del documento no se repite como campo.
tests/test_semilla_c3.py comprueba que, una vez cargados, los DAO de Firebase devuelven lo mismo
que los de memoria.
"""
import copy

from ..memory import memory_store as datos
from .firebaseDAO import ARTISTS, ARTIST_SLOTS, GENRES, SONGS

COLECCIONES = (GENRES, ARTISTS, SONGS, ARTIST_SLOTS)


def _sin(diccionario, *claves):
    return {k: v for k, v in copy.deepcopy(diccionario).items() if k not in claves}


def sembrar(conector):
    """Escribe los datos de prueba de C3. Devuelve cuántos documentos ha escrito."""
    nombres = {genre_id: g["description"] for genre_id, g in datos.GENRES.items()}
    lote = conector.lote()
    n = 0
    for genre_id, genero in datos.GENRES.items():
        lote.set(conector.coleccion(GENRES).document(genre_id), {"id": genre_id, **genero})
        n += 1
    for artist_id, artista in datos.ARTISTS.items():
        doc = _sin(artista, "artist_id")
        doc["musicgenre"] = nombres.get(doc["musicgenre"], doc["musicgenre"])
        lote.set(conector.coleccion(ARTISTS).document(artist_id), doc)
        n += 1
    for song_id, cancion in datos.SONGS.items():
        doc = _sin(cancion, "song_id")
        doc["musicgenre"] = nombres.get(doc["musicgenre"], doc["musicgenre"])
        lote.set(conector.coleccion(SONGS).document(song_id), doc)
        n += 1
    for artist_id, slots in datos.ARTIST_SLOTS.items():
        lote.set(conector.coleccion(ARTIST_SLOTS).document(artist_id), {"slots": copy.deepcopy(slots)})
        n += 1
    lote.commit()
    return n
