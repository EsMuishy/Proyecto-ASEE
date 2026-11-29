# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c3_catalogo.models.artist import Artist
from c3_catalogo.models.artist_create import ArtistCreate
from c3_catalogo.models.artist_update import ArtistUpdate
from c3_catalogo.models.error import Error
from c3_catalogo.security_api import get_token_bearerAuth

class BaseArtistasApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseArtistasApi.subclasses = BaseArtistasApi.subclasses + (cls,)
    async def create_artist(
        self,
        artist_create: ArtistCreate,
    ) -> Artist:
        """Da de alta un artista en el catálogo con &#x60;status: active&#x60;. Publica EV-06 ArtistaActualizado para que C7 conozca su género (RN-C7-04). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def get_artist(
        self,
        artist_id: Annotated[StrictStr, Field(description="Identificador del artista.")],
    ) -> Artist:
        """Ficha pública del artista, también los archivados. No requiere comunicación con otros componentes."""
        ...


    async def list_artists(
        self,
        genre: Annotated[Optional[StrictStr], Field(description="Filtra por género.")],
        q: Annotated[Optional[StrictStr], Field(description="Busca por nombre.")],
        ids: Annotated[Optional[Annotated[List[StrictStr], Field(max_length=100)]], Field(description="Lista de identificadores separados por comas. Permite a C8 componer el detalle de un evento (I-04) y a C7 completar sus recomendaciones (I-12) con **una sola llamada** en lugar de una por artista. Los ids que no existan se omiten.")],
        limit: Annotated[Optional[Annotated[int, Field(le=100, strict=True, ge=1)]], Field(description="Número máximo de resultados.")],
        offset: Annotated[Optional[Annotated[int, Field(strict=True, ge=0)]], Field(description="Número de resultados a saltar (paginación).")],
    ) -> List[Artist]:
        """Solo artistas &#x60;active&#x60;; incluye &#x60;num_songs&#x60;. Ordenados por nombre. No requiere comunicación con otros componentes."""
        ...


    async def update_artist(
        self,
        artist_id: Annotated[StrictStr, Field(description="Identificador del artista.")],
        artist_update: ArtistUpdate,
    ) -> Artist:
        """Modifica los datos del artista o lo archiva. Los artistas no se borran: se archivan con &#x60;status: archived&#x60; (RN-C3-02). Solo se puede archivar si no tiene actuaciones activas según la réplica local &#x60;artist_slots&#x60;, sin consultar a C2. Publica EV-06. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...
