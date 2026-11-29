# dao/firebase/semilla.py
"""
Carga en Firestore los datos de prueba del modo memoria (dao/memory/memory_store.py).

Solo se usa con el emulador de Firebase de docker-compose.yml (Práctica 3), que arranca vacío:
lo llama servicios/sembrar_emulador.py desde el contenedor "semilla". Nunca contra la base de
datos real de PI.

En C2 los datos de memoria ya tienen el formato de los documentos de Firestore (los dos modos usan
dao/conversion.py), así que se copian tal cual: events/{event_id} y slots/{slot_id}.
tests/test_semilla_c2.py comprueba que los DAO de Firebase devuelven lo mismo que los de memoria.
"""
import copy

from ..memory import memory_store as datos
from .firebaseDAO import EVENTS, SLOTS

COLECCIONES = (EVENTS, SLOTS)


def sembrar(conector):
    """Escribe los eventos y las actuaciones de prueba. Devuelve cuántos documentos ha escrito."""
    lote = conector.lote()
    n = 0
    for coleccion, documentos in ((EVENTS, datos.EVENTS), (SLOTS, datos.SLOTS)):
        for doc_id, doc in documentos.items():
            lote.set(conector.coleccion(coleccion).document(doc_id), copy.deepcopy(doc))
            n += 1
    lote.commit()
    return n
