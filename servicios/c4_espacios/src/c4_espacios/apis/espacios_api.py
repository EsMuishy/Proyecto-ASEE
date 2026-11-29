# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c4_espacios.apis.espacios_api_base import BaseEspaciosApi
import c4_espacios.impl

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

from c4_espacios.models.extra_models import TokenModel  # noqa: F401
from pydantic import Field, StrictStr
from typing import List, Optional, Union
from typing_extensions import Annotated
from c4_espacios.models.error import Error
from c4_espacios.models.space import Space
from c4_espacios.models.space_create import SpaceCreate
from c4_espacios.models.space_status import SpaceStatus
from c4_espacios.models.space_type import SpaceType
from c4_espacios.models.space_update import SpaceUpdate
from c4_espacios.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c4_espacios.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/spaces",
    status_code=201,
    responses={
        201: {"model": Space, "description": "Espacio creado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        409: {"model": Error, "description": "El evento ha finalizado, o todavía no está en la réplica &#x60;event_refs&#x60; (consistencia eventual: el EV-17 aún no ha llegado; se puede reintentar en unos segundos)."},
    },
    tags=["Espacios"],
    summary="Crear un espacio",
    response_model_by_alias=True,
)
async def create_space(
    space_create: SpaceCreate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Space:
    """Da de alta un espacio del recinto de un evento. Se crea en estado &#x60;free&#x60;. Se admiten eventos &#x60;draft&#x60; o &#x60;published&#x60; según la réplica &#x60;event_refs&#x60;, para preparar el recinto (y sus escenarios) antes de publicar el evento (RN-C4-06, ADR-16); nunca &#x60;finished&#x60;. Publica EV-18 EspacioActualizado para que C7 conozca los espacios alquilables del evento. No requiere comunicación síncrona con otros componentes.  **Roles permitidos:** admin."""
    if not BaseEspaciosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEspaciosApi.subclasses[0]().create_space(space_create)


@router.get(
    "/spaces/{space_id}",
    responses={
        200: {"model": Space, "description": "Espacio."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Espacios"],
    summary="Obtener un espacio",
    response_model_by_alias=True,
)
async def get_space(
    space_id: Annotated[StrictStr, Field(description="Identificador del espacio.")] = Path(..., description="Identificador del espacio."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Space:
    """Devuelve un espacio a partir de su identificador. **Autenticación opcional:** un espacio de un evento en borrador solo lo ve el rol &#x60;admin&#x60;; para el resto responde 404 (RN-C2-05). No requiere comunicación con otros componentes."""
    if not BaseEspaciosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEspaciosApi.subclasses[0]().get_space(space_id)


@router.get(
    "/spaces",
    responses={
        200: {"model": List[Space], "description": "Espacios."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
    },
    tags=["Espacios"],
    summary="Listar y filtrar espacios",
    response_model_by_alias=True,
)
async def list_spaces(
    event_id: Annotated[Optional[StrictStr], Field(description="Evento.")] = Query(None, description="Evento.", alias="event_id"),
    space_type: Annotated[Optional[SpaceType], Field(description="Tipo de espacio.")] = Query(None, description="Tipo de espacio.", alias="space_type"),
    max_size: Annotated[Optional[Union[Annotated[float, Field(ge=0)], Annotated[int, Field(ge=0)]]], Field(description="Superficie máxima (m²).")] = Query(None, description="Superficie máxima (m²).", alias="max_size"),
    location: Annotated[Optional[StrictStr], Field(description="Subcadena de la ubicación.")] = Query(None, description="Subcadena de la ubicación.", alias="location"),
    max_price: Annotated[Optional[Union[Annotated[float, Field(ge=0)], Annotated[int, Field(ge=0)]]], Field(description="Precio máximo (€).")] = Query(None, description="Precio máximo (€).", alias="max_price"),
    status: Annotated[Optional[SpaceStatus], Field(description="Estado. Por defecto, todos.")] = Query(None, description="Estado. Por defecto, todos.", alias="status"),
    limit: Annotated[Optional[Annotated[int, Field(le=100, ge=1)]], Field(description="Número máximo de resultados.")] = Query(50, description="Número máximo de resultados.", alias="limit", ge=1, le=100),
    offset: Annotated[Optional[Annotated[int, Field(ge=0)]], Field(description="Número de resultados a saltar (paginación).")] = Query(0, description="Número de resultados a saltar (paginación).", alias="offset", ge=0),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Space]:
    """Devuelve los espacios del recinto, con filtros por evento, tipo, tamaño, ubicación, precio y estado. **Autenticación opcional:** sin contexto o con rol &#x60;client&#x60; o &#x60;provider&#x60; solo devuelve espacios de eventos &#x60;published&#x60; o &#x60;finished&#x60; según &#x60;event_refs&#x60;; el rol &#x60;admin&#x60; ve también los de eventos en borrador. No requiere comunicación con otros componentes."""
    if not BaseEspaciosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEspaciosApi.subclasses[0]().list_spaces(event_id, space_type, max_size, location, max_price, status, limit, offset)


@router.patch(
    "/spaces/{space_id}",
    responses={
        200: {"model": Space, "description": "Espacio actualizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "El espacio está solicitado o alquilado y se intenta cambiar su tipo, o el evento ha finalizado."},
    },
    tags=["Espacios"],
    summary="Modificar un espacio",
    response_model_by_alias=True,
)
async def update_space(
    space_id: Annotated[StrictStr, Field(description="Identificador del espacio.")] = Path(..., description="Identificador del espacio."),
    space_update: SpaceUpdate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Space:
    """Modifica los datos de un espacio. No se puede cambiar &#x60;space_type&#x60; de un espacio solicitado o alquilado, ni modificar espacios de eventos &#x60;finished&#x60; (RN-C4-06). Publica EV-18 EspacioActualizado. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseEspaciosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEspaciosApi.subclasses[0]().update_space(space_id, space_update)
