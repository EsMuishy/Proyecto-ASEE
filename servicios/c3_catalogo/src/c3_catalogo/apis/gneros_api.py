# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c3_catalogo.apis.gneros_api_base import BaseGnerosApi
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
from typing import List
from c3_catalogo.models.error import Error
from c3_catalogo.models.genre import Genre
from c3_catalogo.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c3_catalogo.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/genres",
    status_code=201,
    responses={
        201: {"model": Genre, "description": "Género creado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        409: {"model": Error, "description": "La operación entra en conflicto con el estado actual del recurso."},
    },
    tags=["Géneros"],
    summary="Crear un género",
    response_model_by_alias=True,
)
async def create_genre(
    genre: Genre = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Genre:
    """Da de alta un género musical nuevo. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseGnerosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseGnerosApi.subclasses[0]().create_genre(genre)


@router.get(
    "/genres",
    responses={
        200: {"model": List[Genre], "description": "Géneros."},
        500: {"model": Error, "description": "Error inesperado del servidor."},
    },
    tags=["Géneros"],
    summary="Listar géneros",
    response_model_by_alias=True,
)
async def list_genres(
) -> List[Genre]:
    """Devuelve los géneros musicales disponibles. No requiere comunicación con otros componentes."""
    if not BaseGnerosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseGnerosApi.subclasses[0]().list_genres()
