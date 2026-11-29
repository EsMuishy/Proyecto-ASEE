from abc import ABC, abstractmethod


# ============================================================
#  INTERFAZ (contrato) del DAO de canciones.
#  Declara QUE metodos existen, sin decir COMO funcionan.
#  Cualquier DAO de canciones (Firebase o memoria) DEBE
#  implementar todos estos metodos con el MISMO nombre.
# ============================================================
class InterfaceSongDAO(ABC):

    @abstractmethod
    def get_songs(self):
        pass

    @abstractmethod
    def get_songs_by_artist(self, artist_id):
        pass
