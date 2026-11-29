"""
Firestore falso en memoria para las pruebas de los DAO de Firebase, sin red ni clave de servicio.

Imita la parte del cliente de Firestore que usan nuestros DAO: colecciones y subcolecciones,
documentos (get, set con merge, update, create, delete), stream, where("campo", "==", valor),
limit, lotes y transacciones (las escrituras se aplican al final, como en Firestore).

Uso en una prueba:
    from firestore_falso import ConectorFalso
    conector = ConectorFalso()
    factoria = FirebaseDAOFactory(conector)
"""
import copy
import uuid


class Instantanea:
    def __init__(self, referencia, datos):
        self.reference = referencia
        self.id = referencia.id
        self._datos = copy.deepcopy(datos)
        self.exists = datos is not None

    def to_dict(self):
        return copy.deepcopy(self._datos)

    def get(self, campo):
        return (self._datos or {}).get(campo)


class Documento:
    def __init__(self, db, ruta):
        self._db = db
        self.path = ruta
        self.id = ruta.rsplit("/", 1)[-1]

    def get(self, transaction=None):
        return Instantanea(self, self._db.datos.get(self.path))

    def set(self, datos, merge=False):
        anterior = self._db.datos.get(self.path) if merge else None
        self._db.datos[self.path] = {**(anterior or {}), **copy.deepcopy(datos)}

    def update(self, datos):
        if self.path not in self._db.datos:
            raise KeyError(f"No existe {self.path}")
        self._db.datos[self.path].update(copy.deepcopy(datos))

    def create(self, datos):
        if self.path in self._db.datos:
            raise ValueError(f"Ya existe {self.path}")
        self.set(datos)

    def delete(self):
        self._db.datos.pop(self.path, None)

    def collection(self, nombre):
        return Coleccion(self._db, f"{self.path}/{nombre}")


class Coleccion:
    def __init__(self, db, ruta, filtros=(), maximo=None):
        self._db = db
        self._ruta = ruta
        self._filtros = filtros
        self._maximo = maximo
        self.id = ruta.rsplit("/", 1)[-1]

    def document(self, doc_id=None):
        return Documento(self._db, f"{self._ruta}/{doc_id or uuid.uuid4().hex[:20]}")

    def add(self, datos):
        doc = self.document()
        doc.set(datos)
        return None, doc

    def where(self, campo, operador, valor):
        if operador != "==":
            raise NotImplementedError("El Firestore falso solo admite where con ==")
        return Coleccion(self._db, self._ruta, self._filtros + ((campo, valor),), self._maximo)

    def limit(self, maximo):
        return Coleccion(self._db, self._ruta, self._filtros, maximo)

    def stream(self, transaction=None):
        prefijo = self._ruta + "/"
        encontrados = []
        for ruta in sorted(self._db.datos):
            if ruta.startswith(prefijo) and "/" not in ruta[len(prefijo):]:
                datos = self._db.datos[ruta]
                if all(datos.get(campo) == valor for campo, valor in self._filtros):
                    encontrados.append(Instantanea(Documento(self._db, ruta), datos))
        return iter(encontrados[:self._maximo] if self._maximo else encontrados)


class Escrituras:
    """Lote o transaccion: guarda las escrituras y las aplica todas al final."""

    def __init__(self):
        self._pendientes = []

    def set(self, referencia, datos, merge=False):
        self._pendientes.append(lambda: referencia.set(datos, merge=merge))

    def update(self, referencia, datos):
        self._pendientes.append(lambda: referencia.update(datos))

    def create(self, referencia, datos):
        self._pendientes.append(lambda: referencia.create(datos))

    def delete(self, referencia):
        self._pendientes.append(referencia.delete)

    def commit(self):
        for escritura in self._pendientes:
            escritura()
        self._pendientes = []


class FirestoreFalso:
    def __init__(self):
        self.datos = {}        # ruta del documento -> dict

    def collection(self, nombre):
        return Coleccion(self, nombre)

    def batch(self):
        return Escrituras()


class ConectorFalso:
    """Sustituye a FirebaseConnector en las pruebas."""

    def __init__(self):
        self.db = FirestoreFalso()
        self.proyecto = "subsonic-pruebas"

    def coleccion(self, nombre):
        return self.db.collection(nombre)

    def transaccion(self, funcion):
        transaccion = Escrituras()
        resultado = funcion(transaccion)
        transaccion.commit()
        return resultado

    def lote(self):
        return self.db.batch()
