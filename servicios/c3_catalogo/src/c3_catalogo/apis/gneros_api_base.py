# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from typing import List
from c3_catalogo.models.error import Error
from c3_catalogo.models.genre import Genre
from c3_catalogo.security_api import get_token_bearerAuth

class BaseGnerosApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseGnerosApi.subclasses = BaseGnerosApi.subclasses + (cls,)
    async def create_genre(
        self,
        genre: Genre,
    ) -> Genre:
        """Da de alta un género musical nuevo. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def list_genres(
        self,
    ) -> List[Genre]:
        """Devuelve los géneros musicales disponibles. No requiere comunicación con otros componentes."""
        ...
