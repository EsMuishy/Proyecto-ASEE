"""Logica de negocio de las canciones de C3 (tag Canciones de c3-catalogo.yaml)."""
import uuid
from datetime import date

from ..apis.canciones_api_base import BaseCancionesApi
from ..dao.factory import get_factory
from ..models.song import Song
from .comun import ErrorApi, requerir_rol


def _buscar_cancion(song_id):
    song = get_factory().getSongDAO().get_song(song_id)
    if song is None:
        raise ErrorApi.no_encontrado("No existe la canción.")
    return song


class Canciones(BaseCancionesApi):

    async def list_songs(self, genre, sort, limit, offset):
        if sort not in (None, "title", "-created_at"):
            raise ErrorApi.datos_no_validos("sort debe ser 'title' o '-created_at'.")
        canciones = get_factory().getSongDAO().get_songs()
        if genre:
            canciones = [c for c in canciones if c.musicgenre == genre]
        if sort == "-created_at":
            canciones.sort(key=lambda c: c.created_at or date.min, reverse=True)
        else:
            canciones.sort(key=lambda c: c.title.lower())
        inicio = offset or 0
        return canciones[inicio:inicio + (limit or 50)]

    async def get_song(self, song_id):
        return _buscar_cancion(song_id)

    async def list_artist_songs(self, artist_id):
        if get_factory().getArtistDAO().get_artist(artist_id) is None:
            raise ErrorApi.no_encontrado("No existe el artista.")
        return get_factory().getSongDAO().get_songs_by_artist(artist_id)

    async def create_song(self, artist_id, song_create):
        requerir_rol("admin")
        artist = get_factory().getArtistDAO().get_artist(artist_id)
        if artist is None:
            raise ErrorApi.no_encontrado("No existe el artista.")
        # RN-C3-01: la cancion pertenece al artista y toma su genero.
        song = Song(**song_create.model_dump(), song_id=f"song_{uuid.uuid4().hex[:8]}",
                    artist_id=artist_id, author=artist.name, musicgenre=artist.musicgenre,
                    created_at=date.today())
        get_factory().getSongDAO().create_song(song)
        return song

    async def update_song(self, song_id, song_update):
        requerir_rol("admin")
        cambios = song_update.model_dump(exclude_unset=True)
        if not cambios:
            raise ErrorApi.datos_no_validos("Indica al menos un campo que modificar.")
        _buscar_cancion(song_id)
        return get_factory().getSongDAO().update_song(song_id, cambios)

    async def delete_song(self, song_id):
        requerir_rol("admin")
        _buscar_cancion(song_id)
        get_factory().getSongDAO().delete_song(song_id)
