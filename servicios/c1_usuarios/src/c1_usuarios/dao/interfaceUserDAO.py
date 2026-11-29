from abc import ABC, abstractmethod


class InterfaceUserDAO(ABC):
    """
    Coleccion users. Cada cambio incrementa version (ADR-17) y, si lleva evento de dominio,
    lo guarda en outbox_c1 en la misma transaccion (ADR-13): o se guardan los dos o ninguno.
    """

    @abstractmethod
    def get_users(self):
        """Todos los usuarios, como lista de User."""

    @abstractmethod
    def get_user(self, user_id):
        """User o None si no existe."""

    @abstractmethod
    def create_user_if_absent(self, user, evento=None):
        """Da de alta el usuario si no existe todavia (dos inicios de sesion a la vez no lo
        duplican). Devuelve (User guardado, True si se ha creado ahora). `evento` solo se
        guarda si se crea."""

    @abstractmethod
    def update_user(self, user_id, cambios, evento=None):
        """Aplica el dict de cambios, incrementa version y devuelve el User (None si no existe).
        `evento` es una funcion que recibe el User ya actualizado y devuelve el evento."""

    @abstractmethod
    def set_claim_pending(self, user_id, pendiente):
        """Marca que el claim 'role' de Firebase Authentication esta por actualizar (I-16).
        No cambia la version: no es un cambio del usuario."""

    @abstractmethod
    def get_claims_pending(self):
        """Usuarios cuyo claim 'role' falta por actualizar."""
