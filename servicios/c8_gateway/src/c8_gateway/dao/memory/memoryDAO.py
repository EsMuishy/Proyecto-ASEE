# dao/memory/memoryDAO.py
"""DAOs de C8 con datos en memoria del proceso."""
import secrets
from datetime import datetime, timedelta, timezone

from ..interfaceAuthDAO import InterfaceAuthDAO, TokenNoValido
from ..interfaceRevocationDAO import InterfaceRevocationDAO
from ..interfaceSessionDAO import InterfaceSessionDAO
from . import memory_store as store

VIDA = timedelta(hours=1)          # vida de una sesion y de una revocacion


def _ahora():
    return datetime.now(timezone.utc)


class MemorySessionDAO(InterfaceSessionDAO):

    def create_session(self, user_id, role):
        ahora = _ahora()
        sesion = {"session_id": secrets.token_urlsafe(32), "user_id": user_id, "role": role,
                  "created_at": ahora, "expires_at": ahora + VIDA}
        store.SESIONES[sesion["session_id"]] = sesion
        return dict(sesion)

    def get_session(self, session_id):
        sesion = store.SESIONES.get(session_id)
        if sesion is None:
            return None
        if sesion["expires_at"] <= _ahora():
            del store.SESIONES[session_id]
            return None
        return dict(sesion)

    def delete_session(self, session_id):
        store.SESIONES.pop(session_id, None)

    def delete_user_sessions(self, user_id):
        ids = [i for i, s in store.SESIONES.items() if s["user_id"] == user_id]    # indice por usuario
        for i in ids:
            del store.SESIONES[i]
        return len(ids)


class MemoryRevocationDAO(InterfaceRevocationDAO):

    def save_revocation(self, user_id, occurred_at, version):
        actual = self.get_revocation(user_id)
        if actual is not None and version <= actual["version"]:
            return False
        store.REVOCACIONES[user_id] = {"user_id": user_id, "occurred_at": occurred_at, "version": version,
                                       "expires_at": _ahora() + VIDA}
        return True

    def get_revocation(self, user_id):
        revocacion = store.REVOCACIONES.get(user_id)
        if revocacion is None:
            return None
        if revocacion["expires_at"] <= _ahora():
            del store.REVOCACIONES[user_id]
            return None
        return dict(revocacion)


class MemoryAuthDAO(InterfaceAuthDAO):
    """Acepta los ID token demo-client, demo-provider y demo-admin (como C1)."""

    def verify_id_token(self, id_token):
        identidad = store.TOKENS_DEMO.get(id_token)
        if identidad is None:
            raise TokenNoValido("Token desconocido")
        return {"uid": identidad["uid"], "role": identidad["role"], "iat": int(_ahora().timestamp())}

    def firebase_disponible(self):
        return False
