from abc import ABC, abstractmethod


class InterfacePhotoDAO(ABC):
    """Fotos de perfil (Firebase Storage). La logica ya ha comprobado el tipo y el tamaño."""

    @abstractmethod
    def save_photo(self, user_id, contenido, content_type):
        """Guarda la imagen (sustituye la anterior) y devuelve su URL publica."""

    @abstractmethod
    def delete_photo(self, user_id):
        """Borra la imagen si existe."""
