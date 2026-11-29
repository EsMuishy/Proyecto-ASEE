# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr, field_validator
from typing import Any, List, Optional
from typing_extensions import Annotated
from c3_catalogo.models.error import Error
from c3_catalogo.models.song import Song
from c3_catalogo.models.song_create import SongCreate
from c3_catalogo.models.song_update import SongUpdate
from c3_catalogo.security_api import get_token_bearerAuth

class BaseCancionesApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseCancionesApi.subclasses = BaseCancionesApi.subclasses + (cls,)
    async def create_song(
        self,
        artist_id: Annotated[StrictStr, Field(description="Identificador del artista.")],
        song_create: SongCreate,
    ) -> Song:
        """La canción queda asociada a este artista (RN-C3-01). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def delete_song(
        self,
        song_id: Annotated[StrictStr, Field(description="Identificador de la canción.")],
    ) -> None:
        """Elimina una canción del catálogo. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def get_song(
        self,
        song_id: Annotated[StrictStr, Field(description="Identificador de la canción.")],
    ) -> Song:
        """Devuelve una canción a partir de su identificador. No requiere comunicación con otros componentes."""
        ...


    async def list_artist_songs(
        self,
        artist_id: Annotated[StrictStr, Field(description="Identificador del artista.")],
    ) -> List[Song]:
        """Devuelve las canciones de un artista. No requiere comunicación con otros componentes."""
        ...


    async def list_songs(
        self,
        genre: Annotated[Optional[StrictStr], Field(description="Filtra por género.")],
        sort: Annotated[Optional[StrictStr], Field(description="Orden.")],
        limit: Annotated[Optional[Annotated[int, Field(le=100, strict=True, ge=1)]], Field(description="Número máximo de resultados.")],
        offset: Annotated[Optional[Annotated[int, Field(strict=True, ge=0)]], Field(description="Número de resultados a saltar (paginación).")],
    ) -> List[Song]:
        """Devuelve las canciones del catálogo, con la opción de filtrar por género. No requiere comunicación con otros componentes."""
        ...


    async def update_song(
        self,
        song_id: Annotated[StrictStr, Field(description="Identificador de la canción.")],
        song_update: SongUpdate,
    ) -> Song:
        """Modifica los datos de una canción. Su artista y su género no cambian (RN-C3-01). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...
