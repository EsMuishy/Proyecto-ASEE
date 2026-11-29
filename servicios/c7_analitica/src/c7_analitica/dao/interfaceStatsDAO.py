from abc import ABC, abstractmethod


class InterfaceStatsDAO(ABC):
    """Lectura de las vistas agregadas (stats_*). Cada metodo devuelve dicts con los campos que
    escribe impl/proyecciones.py. Las escrituras solo se hacen al ingerir un evento (InterfaceIngestDAO)."""

    @abstractmethod
    def get_event_sales(self, event_id):
        """Documento de stats_event_sales del evento, o None si todavia no se sabe nada de el."""

    @abstractmethod
    def get_all_event_sales(self):
        """dict event_id -> documento de stats_event_sales."""

    @abstractmethod
    def get_all_space_stats(self):
        """dict event_id -> documento de stats_spaces (incluye el de los espacios sin evento)."""

    @abstractmethod
    def get_all_merch_stats(self):
        """dict merch_id -> documento de stats_merch."""

    @abstractmethod
    def get_user_roles(self):
        """dict rol -> numero de usuarios."""

    @abstractmethod
    def get_all_artist_stats(self):
        """dict artist_id -> {musicgenre, status, version}."""
