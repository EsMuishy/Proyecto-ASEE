"""
Unidad de trabajo de la ingesta de un evento de dominio.

La logica de negocio lee y escribe los documentos a traves de una Vista, sin saber si debajo hay
memoria o Firestore. Las lecturas ven lo que ya se ha escrito en esta misma vista; las escrituras no
se aplican hasta que el DAO las confirma (en memoria, de golpe; en Firestore, dentro de la transaccion,
despues de todas las lecturas, como exige Firestore).
"""
import copy


class Vista:
    def __init__(self, leer, listar):
        self._leer = leer          # leer(coleccion, doc_id) -> dict o None
        self._listar = listar      # listar(coleccion) -> {doc_id: dict}
        self.cambios = {}          # (coleccion, doc_id) -> dict (set) o None (delete), en orden de escritura

    def get(self, coleccion, doc_id):
        if (coleccion, doc_id) in self.cambios:
            return copy.deepcopy(self.cambios[(coleccion, doc_id)])
        return copy.deepcopy(self._leer(coleccion, doc_id))

    def lista(self, coleccion):
        docs = copy.deepcopy(self._listar(coleccion))
        for (col, doc_id), datos in self.cambios.items():
            if col == coleccion:
                if datos is None:
                    docs.pop(doc_id, None)
                else:
                    docs[doc_id] = copy.deepcopy(datos)
        return docs

    def set(self, coleccion, doc_id, datos):
        self.cambios[(coleccion, doc_id)] = copy.deepcopy(datos)

    def delete(self, coleccion, doc_id):
        self.cambios[(coleccion, doc_id)] = None
