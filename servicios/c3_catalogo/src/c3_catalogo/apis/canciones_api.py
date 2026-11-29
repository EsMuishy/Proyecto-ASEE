# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c3_catalogo.apis.canciones_api_base import BaseCancionesApi
import c3_catalogo.impl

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

from c3_catalogo.models.extra_models import TokenModel  # noqa: F401
from pydantic import Field, StrictStr, field_validator
from typing import Any, List, Optional
from typing_extensions import Annotated
from c3_catalogo.models.error import Error
from c3_catalogo.models.song import Song
from c3_catalogo.models.song_create import SongCreate
from c3_catalogo.models.song_update import SongUpdate
from c3_catalogo.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c3_catalogo.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/artists/{artist_id}/songs",
    status_code=201,
    responses={
        201: {"model": Song, "description": "Canción creada."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Canciones"],
    summary="Añadir una canción al artista",
    response_model_by_alias=True,
)
async def create_song(
    artist_id: Annotated[StrictStr, Field(description="Identificador del artista.")] = Path(..., description="Identificador del artista."),
    song_create: SongCreate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Song:
    """La canción queda asociada a este artista (RN-C3-01). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseCancionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseCancionesApi.subclasses[0]().create_song(artist_id, song_create)


@router.delete(
    "/songs/{song_id}",
    status_code=204,
    responses={
        204: {"description": "Eliminada."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Canciones"],
    summary="Eliminar una canción",
    response_model_by_alias=True,
)
async def delete_song(
    song_id: Annotated[StrictStr, Field(description="Identificador de la canción.")] = Path(..., description="Identificador de la canción."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> None:
    """Elimina una canción del catálogo. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseCancionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseCancionesApi.subclasses[0]().delete_song(song_id)


@router.get(
    "/songs/{song_id}",
    responses={
        200: {"model": Song, "description": "Canción."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Canciones"],
    summary="Obtener una canción",
    response_model_by_alias=True,
)
async def get_song(
    song_id: Annotated[StrictStr, Field(description="Identificador de la canción.")] = Path(..., description="Identificador de la canción."),
) -> Song:
    """Devuelve una canción a partir de su identificador. No requiere comunicación con otros componentes."""
    if not BaseCancionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseCancionesApi.subclasses[0]().get_song(song_id)


@router.get(
    "/artists/{artist_id}/songs",
    responses={
        200: {"model": List[Song], "description": "Canciones."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Canciones"],
    summary="Canciones de un artista",
    response_model_by_alias=True,
)
async def list_artist_songs(
    artist_id: Annotated[StrictStr, Field(description="Identificador del artista.")] = Path(..., description="Identificador del artista."),
) -> List[Song]:
    """Devuelve las canciones de un artista. No requiere comunicación con otros componentes."""
    if not BaseCancionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseCancionesApi.subclasses[0]().list_artist_songs(artist_id)


@router.get(
    "/songs",
    responses={
        200: {"model": List[Song], "description": "Canciones."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
    },
    tags=["Canciones"],
    summary="Listar canciones",
    response_model_by_alias=True,
)
async def list_songs(
    genre: Annotated[Optional[StrictStr], Field(description="Filtra por género.")] = Query(None, description="Filtra por género.", alias="genre"),
    sort: Annotated[Optional[StrictStr], Field(description="Orden.")] = Query("title", description="Orden.", alias="sort"),
    limit: Annotated[Optional[Annotated[int, Field(le=100, ge=1)]], Field(description="Número máximo de resultados.")] = Query(50, description="Número máximo de resultados.", alias="limit", ge=1, le=100),
    offset: Annotated[Optional[Annotated[int, Field(ge=0)]], Field(description="Número de resultados a saltar (paginación).")] = Query(0, description="Número de resultados a saltar (paginación).", alias="offset", ge=0),
) -> List[Song]:
    """Devuelve las canciones del catálogo, con la opción de filtrar por género. No requiere comunicación con otros componentes."""
    if not BaseCancionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseCancionesApi.subclasses[0]().list_songs(genre, sort, limit, offset)


@router.patch(
    "/songs/{song_id}",
    responses={
        200: {"model": Song, "description": "Canción actualizada."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Canciones"],
    summary="Modificar una canción",
    response_model_by_alias=True,
)
async def update_song(
    song_id: Annotated[StrictStr, Field(description="Identificador de la canción.")] = Path(..., description="Identificador de la canción."),
    song_update: SongUpdate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Song:
    """Modifica los datos de una canción. Su artista y su género no cambian (RN-C3-01). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseCancionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseCancionesApi.subclasses[0]().update_song(song_id, song_update)
