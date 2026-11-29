# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c8_gateway.apis.catlogo_api_base import BaseCatlogoApi
import c8_gateway.impl

from fastapi import (  # noqa: F401
    APIRouter,
    Body,
    Cookie,
    Depends,
    Form,
    Header,
    HTTPException,
    Path,
    Query,
    Response,
    Security,
    status,
)

from c8_gateway.models.extra_models import TokenModel  # noqa: F401
from pydantic import Field, StrictStr
from typing import List
from typing_extensions import Annotated
from c8_gateway.models.artist import Artist
from c8_gateway.models.artist_detail import ArtistDetail
from c8_gateway.models.error import Error


router = APIRouter()

ns_pkg = c8_gateway.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/artists/{artist_id}",
    responses={
        200: {"model": ArtistDetail, "description": "Artista, canciones y artistas recomendados."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Catálogo"],
    summary="Detalle de un artista",
    response_model_by_alias=True,
)
async def get_artist_detail(
    artist_id: Annotated[StrictStr, Field(description="Artista.")] = Path(..., description="Artista."),
) -> ArtistDetail:
    """**Comunicación síncrona de tipo consulta** con dos componentes, cuyas respuestas se combinan en una sola:  - C8 → C3 · &#x60;GET /artists/{artist_id}&#x60; y &#x60;GET /artists/{artist_id}/songs&#x60;: ficha y canciones del artista. - C8 → C7 · &#x60;GET /recommendations/artists/{artist_id}&#x60; (I-13): artistas similares."""
    if not BaseCatlogoApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseCatlogoApi.subclasses[0]().get_artist_detail(artist_id)


@router.get(
    "/artists",
    responses={
        200: {"model": List[Artist], "description": "Artistas con número de canciones."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Catálogo"],
    summary="Listar artistas",
    response_model_by_alias=True,
)
async def list_artists(
) -> List[Artist]:
    """**Comunicación síncrona de tipo consulta:** C8 → C3 · &#x60;GET /artists&#x60;."""
    if not BaseCatlogoApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseCatlogoApi.subclasses[0]().list_artists()
