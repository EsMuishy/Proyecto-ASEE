# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List
from typing_extensions import Annotated
from c8_gateway.models.artist import Artist
from c8_gateway.models.artist_detail import ArtistDetail
from c8_gateway.models.error import Error


class BaseCatlogoApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseCatlogoApi.subclasses = BaseCatlogoApi.subclasses + (cls,)
    async def get_artist_detail(
        self,
        artist_id: Annotated[StrictStr, Field(description="Artista.")],
    ) -> ArtistDetail:
        """**Comunicación síncrona de tipo consulta** con dos componentes, cuyas respuestas se combinan en una sola:  - C8 → C3 · &#x60;GET /artists/{artist_id}&#x60; y &#x60;GET /artists/{artist_id}/songs&#x60;: ficha y canciones del artista. - C8 → C7 · &#x60;GET /recommendations/artists/{artist_id}&#x60; (I-13): artistas similares."""
        ...


    async def list_artists(
        self,
    ) -> List[Artist]:
        """**Comunicación síncrona de tipo consulta:** C8 → C3 · &#x60;GET /artists&#x60;."""
        ...
