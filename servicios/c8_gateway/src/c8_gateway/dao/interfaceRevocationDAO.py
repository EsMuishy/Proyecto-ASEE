from abc import ABC, abstractmethod


class InterfaceRevocationDAO(ABC):
    """role_revocations: ultimo cambio de rol de cada usuario (RN-C8-05, ADR-17)."""

    @abstractmethod
    def save_revocation(self, user_id, occurred_at, version):
        """Guarda la revocacion solo si `version` es mayor que la guardada (un EV-02 repetido o viejo se
        descarta). Caduca a la hora. Devuelve True si la ha guardado."""

    @abstractmethod
    def get_revocation(self, user_id):
        """{user_id, occurred_at (datetime con zona), version, expires_at} o None si no hay o ha caducado."""
