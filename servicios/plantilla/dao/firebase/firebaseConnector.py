"""
Conexion con Firebase (Firestore, Authentication y Storage). Es igual en los 8 microservicios.

Todos usan el mismo proyecto de Firebase (el de PI), pero cada microservicio solo lee y escribe
SUS colecciones (memoria 5.1 y 5.2). La lista de colecciones de cada uno, con sus campos, esta
en servicios/MODELO_DATOS.md.

Base de datos de Firestore (SUBSONIC_FIRESTORE_BD):
  - sin definir: la base de datos (default) del proyecto, compartida por los 8 (separacion logica).
  - "por-servicio": una base de datos de Firestore propia de este microservicio, con el nombre de
    su codigo (c1 ... c8). Cada una es una instancia aparte (sus propios datos, reglas, indices y
    copias de seguridad), asi que ningun microservicio puede leer ni escribir los datos de otro.
    En el emulador se crean solas; en un proyecto real hay que crearlas antes con
    "gcloud firestore databases create --database=c1 --location=eur3" (una por microservicio).
  - cualquier otro nombre: esa base de datos.
servicios/e2e/test_concurrencia.py comprueba con el emulador que, con "por-servicio" y muchas
peticiones a la vez, cada microservicio solo escribe en la suya.

La clave de servicio se busca en:
  1. la variable de entorno SUBSONIC_FIREBASE_CREDENTIALS, o
  2. subsonic/model/dao/firebase/credentials.json (la misma que usa PI; no se sube a git).

Emulador de Firebase (Práctica 3, contenedor "firebase" de docker-compose.yml): si existe la variable
FIRESTORE_EMULATOR_HOST no hace falta clave de servicio. Se usa el proyecto de GOOGLE_CLOUD_PROJECT
(subsonic-local por defecto) y las bibliotecas de Google mandan cada producto a su emulador con
FIRESTORE_EMULATOR_HOST, FIREBASE_AUTH_EMULATOR_HOST y STORAGE_EMULATOR_HOST.

Uso desde un DAO:

    conector = FirebaseConnector()
    doc = conector.coleccion("artists").document(artist_id).get()

    def cambio(transaccion):
        ref = conector.coleccion("artists").document(artist_id)
        datos = ref.get(transaction=transaccion).to_dict()   # primero se lee...
        transaccion.update(ref, {"version": datos["version"] + 1})   # ...despues se escribe
    conector.transaccion(cambio)
"""
import json
import os
from datetime import datetime, timezone

# src/<paquete>/dao/firebase -> raiz del repositorio
_RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 6)
_CLAVE_PI = os.path.join(_RAIZ, "subsonic", "model", "dao", "firebase", "credentials.json")
_CONFIG_WEB_PI = os.path.join(_RAIZ, "subsonic", "firebase_web_config.json")


PROYECTO_EMULADOR = "subsonic-local"
BD_POR_DEFECTO = "(default)"
# Codigo del microservicio a partir de su paquete: "c3_catalogo.dao.firebase..." -> "c3"
CODIGO = __name__.split(".")[0].split("_")[0]


def base_de_datos():
    """Base de datos de Firestore de este microservicio, segun SUBSONIC_FIRESTORE_BD."""
    valor = os.environ.get("SUBSONIC_FIRESTORE_BD", "").strip()
    if valor.lower() == "por-servicio":
        return CODIGO
    return valor or BD_POR_DEFECTO


def usa_emulador():
    """True si la base de datos es el emulador de Firebase (FIRESTORE_EMULATOR_HOST definida)."""
    return bool(os.environ.get("FIRESTORE_EMULATOR_HOST"))


def proyecto_emulador():
    return os.environ.get("GOOGLE_CLOUD_PROJECT") or os.environ.get("GCLOUD_PROJECT") or PROYECTO_EMULADOR


def ruta_credenciales():
    return os.path.normpath(os.environ.get("SUBSONIC_FIREBASE_CREDENTIALS") or _CLAVE_PI)


def credenciales_disponibles():
    return usa_emulador() or os.path.exists(ruta_credenciales())


def ahora():
    """Fecha-hora actual en ISO 8601 (asi guarda las fechas PI)."""
    return datetime.now(timezone.utc).isoformat()


def _credencial_emulador():
    """Credencial vacía para el emulador: no firma nada, porque el emulador no comprueba la identidad."""
    from firebase_admin import credentials
    from google.auth.credentials import AnonymousCredentials

    class CredencialEmulador(credentials.Base):
        def get_credential(self):
            return AnonymousCredentials()

    return CredencialEmulador()


TANDAS = 4   # tandas de 5 intentos de una transaccion antes de rendirse (ver transaccion())


class ContencionFirestore(Exception):
    """Una transaccion no se ha podido confirmar porque otros procesos cambiaban los mismos documentos."""


class FirebaseConnector:
    """Unico punto de contacto con Firebase. La app de firebase_admin se inicializa una sola vez."""

    def __init__(self):
        import firebase_admin
        from firebase_admin import credentials, firestore

        if usa_emulador():
            self.proyecto = proyecto_emulador()
            try:
                self.app = firebase_admin.get_app()
            except ValueError:
                self.app = firebase_admin.initialize_app(_credencial_emulador(), {"projectId": self.proyecto})
            self.bd = base_de_datos()
            self.db = firestore.client(self.app, database_id=self.bd)
            return
        if not credenciales_disponibles():
            raise RuntimeError(f"No encuentro la clave de servicio de Firebase en {ruta_credenciales()}")
        with open(ruta_credenciales(), encoding="utf-8-sig") as f:
            self.proyecto = json.load(f).get("project_id")
        try:
            self.app = firebase_admin.get_app()
        except ValueError:
            self.app = firebase_admin.initialize_app(credentials.Certificate(ruta_credenciales()))
        self.bd = base_de_datos()
        self.db = firestore.client(self.app, database_id=self.bd)

    def coleccion(self, nombre):
        return self.db.collection(nombre)

    def transaccion(self, funcion):
        """Ejecuta funcion(transaccion) en una transaccion de Firestore y devuelve lo que devuelva.
        Si otro proceso cambia lo leido entre medias, Firestore la repite (hasta 5 veces).

        Con mucha concurrencia sobre el mismo documento (por ejemplo, muchos pedidos a la vez del mismo
        producto: lo comprueba e2e/test_concurrencia.py) esas 5 veces pueden no bastar. Entonces se dan
        hasta TANDAS tandas mas, con una pausa aleatoria corta entre ellas para que no vuelvan a chocar
        todas a la vez; si aun asi no se confirma, lanza ContencionFirestore, que impl/comun.py
        convierte en un 503 con Retry-After (en vez de un 500). Nunca se guarda nada a medias."""
        import random
        import time

        from firebase_admin import firestore
        for tanda in range(TANDAS):
            try:
                return firestore.transactional(funcion)(self.db.transaction())
            except ValueError as e:
                if not str(e).startswith("Failed to commit transaction"):
                    raise
                if tanda == TANDAS - 1:
                    raise ContencionFirestore("Demasiadas peticiones a la vez sobre los mismos datos.") from e
                time.sleep(random.uniform(0.05, 0.3) * (tanda + 1))

    def lote(self):
        """Escritura en bloque (hasta 500 operaciones), sin lecturas."""
        return self.db.batch()

    def bucket(self):
        """Bucket de Firebase Storage: SUBSONIC_STORAGE_BUCKET, el storageBucket de la configuracion
        web de PI (subsonic/firebase_web_config.json) o el de por defecto del proyecto."""
        from firebase_admin import storage
        nombre = os.environ.get("SUBSONIC_STORAGE_BUCKET")
        if not nombre and os.path.exists(_CONFIG_WEB_PI):
            with open(_CONFIG_WEB_PI, encoding="utf-8-sig") as f:
                nombre = json.load(f).get("storageBucket")
        return storage.bucket(nombre or f"{self.proyecto}.firebasestorage.app", app=self.app)
