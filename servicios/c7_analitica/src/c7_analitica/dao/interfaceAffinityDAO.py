from abc import ABC, abstractmethod


class InterfaceAffinityDAO(ABC):
    """user_affinity: solo existe el documento de los usuarios que han dado su consentimiento
    (recommendations_opt_in, RN-C7-05). Se crea, actualiza y borra al ingerir eventos."""

    @abstractmethod
    def get_affinity(self, user_id):
        """{opt_in, genres: {genero: peso}, ...} o None si el usuario no ha dado su consentimiento."""
