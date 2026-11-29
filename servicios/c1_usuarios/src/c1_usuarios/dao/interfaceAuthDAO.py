from abc import ABC, abstractmethod


class TokenNoValido(Exception):
    """El ID token no es valido, ha caducado o ha sido revocado."""


class InterfaceAuthDAO(ABC):
    """Firebase Authentication: la unica dependencia externa de C1 (I-16, ADR-15)."""

    @abstractmethod
    def verify_id_token(self, id_token):
        """Devuelve {"uid", "email", "name"} o lanza TokenNoValido."""

    @abstractmethod
    def set_role(self, user_id, role, revocar=False):
        """Fija el claim 'role' y, si revocar, revoca los tokens de refresco. Es idempotente."""
