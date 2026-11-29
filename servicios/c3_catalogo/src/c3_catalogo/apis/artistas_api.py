# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c3_catalogo.apis.artistas_api_base import BaseArtistasApi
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
from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c3_catalogo.models.artist import Artist
from c3_catalogo.models.artist_create import ArtistCreate
from c3_catalogo.models.artist_update import ArtistUpdate
from c3_catalogo.models.error import Error
from c3_catalogo.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c3_catalogo.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/artists",
    status_code=201,
    responses={
        201: {"model": Artist, "description": "Artista creado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        409: {"model": Error, "description": "Ya existe un artista con ese id."},
    },
    tags=["Artistas"],
    summary="Crear un artista",
    response_model_by_alias=True,
)
async def create_artist(
    artist_create: ArtistCreate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Artist:
    """Da de alta un artista en el catálogo con &#x60;status: active&#x60;. Publica EV-06 ArtistaActualizado para que C7 conozca su género (RN-C7-04). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseArtistasApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseArtistasApi.subclasses[0]().create_artist(artist_create)


@router.get(
    "/artists/{artist_id}",
    responses={
        200: {"model": Artist, "description": "Artista."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Artistas"],
    summary="Obtener un artista",
    response_model_by_alias=True,
)
async def get_artist(
    artist_id: Annotated[StrictStr, Field(description="Identificador del artista.")] = Path(..., description="Identificador del artista."),
) -> Artist:
    """Ficha pública del artista, también los archivados. No requiere comunicación con otros componentes."""
    if not BaseArtistasApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseArtistasApi.subclasses[0]().get_artist(artist_id)


@router.get(
    "/artists",
    responses={
        200: {"model": List[Artist], "description": "Artistas."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
    },
    tags=["Artistas"],
    summary="Listar artistas",
    response_model_by_alias=True,
)
async def list_artists(
    genre: Annotated[Optional[StrictStr], Field(description="Filtra por género.")] = Query(None, description="Filtra por género.", alias="genre"),
    q: Annotated[Optional[StrictStr], Field(description="Busca por nombre.")] = Query(None, description="Busca por nombre.", alias="q"),
    ids: Annotated[Optional[List[StrictStr]], Field(description="Lista de identificadores separados por comas. Permite a C8 componer el detalle de un evento (I-04) y a C7 completar sus recomendaciones (I-12) con **una sola llamada** en lugar de una por artista. Los ids que no existan se omiten.")] = Query(None, description="Lista de identificadores separados por comas. Permite a C8 componer el detalle de un evento (I-04) y a C7 completar sus recomendaciones (I-12) con **una sola llamada** en lugar de una por artista. Los ids que no existan se omiten.", alias="ids"),
    limit: Annotated[Optional[Annotated[int, Field(le=100, ge=1)]], Field(description="Número máximo de resultados.")] = Query(50, description="Número máximo de resultados.", alias="limit", ge=1, le=100),
    offset: Annotated[Optional[Annotated[int, Field(ge=0)]], Field(description="Número de resultados a saltar (paginación).")] = Query(0, description="Número de resultados a saltar (paginación).", alias="offset", ge=0),
) -> List[Artist]:
    """Solo artistas &#x60;active&#x60;; incluye &#x60;num_songs&#x60;. Ordenados por nombre. No requiere comunicación con otros componentes."""
    if not BaseArtistasApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseArtistasApi.subclasses[0]().list_artists(genre, q, ids, limit, offset)


@router.patch(
    "/artists/{artist_id}",
    responses={
        200: {"model": Artist, "description": "Artista actualizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "Se intenta archivar un artista con actuaciones activas según &#x60;artist_slots&#x60; (RN-C3-02)."},
    },
    tags=["Artistas"],
    summary="Modificar un artista",
    response_model_by_alias=True,
)
async def update_artist(
    artist_id: Annotated[StrictStr, Field(description="Identificador del artista.")] = Path(..., description="Identificador del artista."),
    artist_update: ArtistUpdate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Artist:
    """Modifica los datos del artista o lo archiva. Los artistas no se borran: se archivan con &#x60;status: archived&#x60; (RN-C3-02). Solo se puede archivar si no tiene actuaciones activas según la réplica local &#x60;artist_slots&#x60;, sin consultar a C2. Publica EV-06. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseArtistasApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseArtistasApi.subclasses[0]().update_artist(artist_id, artist_update)
