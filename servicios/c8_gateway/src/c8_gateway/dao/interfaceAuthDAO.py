from abc import ABC, abstractmethod


class TokenNoValido(Exception):
    """El ID token no es valido o ha caducado."""


class InterfaceAuthDAO(ABC):
    """Verificacion local de los ID token de Firebase de la API JSON (ADR-15). No llama a C1."""

    @abstractmethod
    def verify_id_token(self, id_token):
        """Devuelve {"uid", "role" (claim, o None si el token no lo trae), "iat" (segundos Unix)}
        o lanza TokenNoValido."""

    @abstractmethod
    def firebase_disponible(self):
        """True si el inicio de sesion con Firebase Authentication esta disponible (falso en modo demo)."""

    def acceso_demo(self):
        """True si se permite entrar como demo_<rol> sin token (POST /auth/demo-session, RN-C8-06).
        Por defecto solo sin Firebase; el DAO de Firebase lo permite tambien con el emulador."""
        return not self.firebase_disponible()
