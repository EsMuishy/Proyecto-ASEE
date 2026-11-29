"""Logica de negocio de los generos de C3 (tag Géneros de c3-catalogo.yaml)."""
from ..apis.gneros_api_base import BaseGnerosApi
from ..dao.factory import get_factory
from .comun import ErrorApi, requerir_rol


class Generos(BaseGnerosApi):

    async def list_genres(self):
        return sorted(get_factory().getGenreDAO().get_genres(), key=lambda g: g.description.lower())

    async def create_genre(self, genre):
        requerir_rol("admin")
        dao = get_factory().getGenreDAO()
        if dao.get_genre(genre.genre_id) is not None:
            raise ErrorApi.conflicto("Ya existe un género con ese id.")
        dao.create_genre(genre)
        return genre
