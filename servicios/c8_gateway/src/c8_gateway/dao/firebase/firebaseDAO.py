# dao/firebase/firebaseDAO.py
"""
DAOs de C8 sobre Firebase (colecciones en servicios/MODELO_DATOS.md):
  user_sessions/{session_id}   user_id, role, created_at, expires_at
  role_revocations/{user_id}   occurred_at, version, expires_at

Los ID token se verifican en local con las claves publicas de Google (firebase_admin.auth.verify_id_token),
sin llamar a C1 ni a Firebase en cada peticion (ADR-15, RN-C8-05).
"""
import secrets
from datetime import datetime, timedelta, timezone

from ..interfaceAuthDAO import InterfaceAuthDAO, TokenNoValido
from ..interfaceRevocationDAO import InterfaceRevocationDAO
from ..interfaceSessionDAO import InterfaceSessionDAO
from .firebaseConnector import usa_emulador

SESIONES = "user_sessions"
REVOCACIONES = "role_revocations"
VIDA = timedelta(hours=1)


def _ahora():
    return datetime.now(timezone.utc)


def _fecha(valor):
    """Firestore devuelve las fechas como datetime con zona horaria."""
    return valor if valor.tzinfo else valor.replace(tzinfo=timezone.utc)


class FirebaseSessionDAO(InterfaceSessionDAO):

    def __init__(self, conector):
        self.conector = conector

    def _ref(self, session_id):
        return self.conector.coleccion(SESIONES).document(session_id)

    def create_session(self, user_id, role):
        ahora = _ahora()
        session_id = secrets.token_urlsafe(32)
        datos = {"user_id": user_id, "role": role, "created_at": ahora, "expires_at": ahora + VIDA}
        self._ref(session_id).set(datos)
        return {"session_id": session_id, **datos}

    def get_session(self, session_id):
        doc = self._ref(session_id).get()
        if not doc.exists:
            return None
        datos = doc.to_dict()
        if _fecha(datos["expires_at"]) <= _ahora():
            self._ref(session_id).delete()
            return None
        return {"session_id": session_id, **datos}

    def delete_session(self, session_id):
        self._ref(session_id).delete()

    def delete_user_sessions(self, user_id):
        docs = list(self.conector.coleccion(SESIONES).where("user_id", "==", user_id).stream())   # indice por usuario
        for doc in docs:
            doc.reference.delete()
        return len(docs)


class FirebaseRevocationDAO(InterfaceRevocationDAO):

    def __init__(self, conector):
        self.conector = conector

    def _ref(self, user_id):
        return self.conector.coleccion(REVOCACIONES).document(user_id)

    def save_revocation(self, user_id, occurred_at, version):
        def guardar(transaccion):
            ref = self._ref(user_id)
            doc = ref.get(transaction=transaccion)
            if doc.exists:
                actual = doc.to_dict()
                if _fecha(actual["expires_at"]) > _ahora() and version <= actual["version"]:
                    return False
            transaccion.set(ref, {"occurred_at": occurred_at, "version": version, "expires_at": _ahora() + VIDA})
            return True
        return self.conector.transaccion(guardar)

    def get_revocation(self, user_id):
        doc = self._ref(user_id).get()
        if not doc.exists:
            return None
        datos = doc.to_dict()
        if _fecha(datos["expires_at"]) <= _ahora():
            return None
        return {"user_id": user_id, **datos, "occurred_at": _fecha(datos["occurred_at"])}


class FirebaseAuthDAO(InterfaceAuthDAO):

    def __init__(self, conector):
        self.conector = conector

    def verify_id_token(self, id_token):
        from firebase_admin import auth
        try:
            datos = auth.verify_id_token(id_token, app=self.conector.app)      # local: sin check_revoked
        except (ValueError, auth.InvalidIdTokenError, auth.UserDisabledError) as e:
            raise TokenNoValido(str(e)) from e
        return {"uid": datos["uid"], "role": datos.get("role"), "iat": datos["iat"]}

    def firebase_disponible(self):
        return True

    def acceso_demo(self):
        """Con el emulador de Firebase (docker-compose.yml, Practica 3) se deja el acceso demo: los
        usuarios demo_<rol> los carga la semilla y no es una base de datos real."""
        return usa_emulador()
