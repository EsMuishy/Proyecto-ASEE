# dao/firebase/semilla.py
"""
Carga en Firestore los datos de prueba del modo memoria (dao/memory/memory_store.py).

Solo se usa con el emulador de Firebase de docker-compose.yml (Práctica 3), que arranca vacío:
lo llama servicios/sembrar_emulador.py desde el contenedor "semilla". Nunca contra la base de
datos real de PI.

C7 no tiene datos propios: son las vistas que habrían construido los eventos de dominio de los
demás microservicios. memory_store.DB ya es {colección: {documento: campos}} con los nombres de
Firestore, así que se copia tal cual. tests/test_semilla_c7.py comprueba que los DAO de Firebase
devuelven lo mismo que los de memoria.
"""
import copy

from ..memory import memory_store as datos

COLECCIONES = tuple(datos.DB)


def sembrar(conector):
    """Escribe las vistas de estadísticas de prueba. Devuelve cuántos documentos ha escrito."""
    lote = conector.lote()
    n = 0
    for coleccion, documentos in datos.DB.items():
        for doc_id, doc in documentos.items():
            lote.set(conector.coleccion(coleccion).document(doc_id), copy.deepcopy(doc))
            n += 1
    lote.commit()
    return n
