from abc import ABC, abstractmethod


class InterfaceSessionDAO(ABC):
    """user_sessions. La cookie `session_id` solo lleva el identificador aleatorio (RN-C8-03)."""

    @abstractmethod
    def create_session(self, user_id, role):
        """Crea una sesion de 1 hora con un session_id aleatorio de 256 bits (secrets.token_urlsafe(32)).
        Devuelve {session_id, user_id, role, created_at, expires_at}."""

    @abstractmethod
    def get_session(self, session_id):
        """La sesion, o None si no existe o ha caducado (una caducada se borra)."""

    @abstractmethod
    def delete_session(self, session_id):
        """Cierra la sesion. No falla si no existe."""

    @abstractmethod
    def delete_user_sessions(self, user_id):
        """Borra todas las sesiones del usuario (cambio de rol, EV-02). Devuelve cuantas ha borrado."""
