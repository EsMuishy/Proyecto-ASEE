from abc import ABC, abstractmethod


class InterfaceIngestDAO(ABC):
    """processed_events + escritura atomica de las vistas (RN-C7-02)."""

    @abstractmethod
    def procesar(self, event_uuid, tipo, aplicar, ahora=None):
        """Procesa un evento de dominio una sola vez, de forma atomica.

        Si event_uuid ya esta en processed_events (y no ha caducado) no hace nada y devuelve False.
        Si no, llama a aplicar(vista) (ver unidad.Vista), y escribe en la misma transaccion los cambios
        y la marca de evento procesado. Si aplicar lanza una excepcion no se escribe nada. Devuelve True."""
