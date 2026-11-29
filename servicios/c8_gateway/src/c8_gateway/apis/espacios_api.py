# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c8_gateway.apis.espacios_api_base import BaseEspaciosApi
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
from typing import List, Optional, Union
from typing_extensions import Annotated
from c8_gateway.models.error import Error
from c8_gateway.models.rental import Rental
from c8_gateway.models.request_rental_request import RequestRentalRequest
from c8_gateway.models.space import Space
from c8_gateway.models.space_type import SpaceType
from c8_gateway.security_api import get_token_cookieAuth, get_token_bearerAuth

router = APIRouter()

ns_pkg = c8_gateway.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/spaces/{space_id}",
    responses={
        200: {"model": Space, "description": "Espacio."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Espacios"],
    summary="Detalle de un espacio",
    response_model_by_alias=True,
)
async def get_space(
    space_id: Annotated[StrictStr, Field(description="Espacio.")] = Path(..., description="Espacio."),
) -> Space:
    """**Comunicación síncrona de tipo consulta:** C8 → C4 · &#x60;GET /spaces/{space_id}&#x60;."""
    if not BaseEspaciosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEspaciosApi.subclasses[0]().get_space(space_id)


@router.get(
    "/spaces",
    responses={
        200: {"model": List[Space], "description": "Espacios."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Espacios"],
    summary="Listar y filtrar espacios",
    response_model_by_alias=True,
)
async def list_spaces(
    space_type: Annotated[Optional[SpaceType], Field(description="Tipo de espacio.")] = Query(None, description="Tipo de espacio.", alias="space_type"),
    max_size: Annotated[Optional[Union[Annotated[float, Field(ge=0)], Annotated[int, Field(ge=0)]]], Field(description="Superficie máxima (m²).")] = Query(None, description="Superficie máxima (m²).", alias="max_size"),
    location: Annotated[Optional[StrictStr], Field(description="Subcadena de la ubicación.")] = Query(None, description="Subcadena de la ubicación.", alias="location"),
    max_price: Annotated[Optional[Union[Annotated[float, Field(ge=0)], Annotated[int, Field(ge=0)]]], Field(description="Precio máximo (€).")] = Query(None, description="Precio máximo (€).", alias="max_price"),
) -> List[Space]:
    """**Comunicación síncrona de tipo consulta:** C8 → C4 · &#x60;GET /spaces&#x60;."""
    if not BaseEspaciosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEspaciosApi.subclasses[0]().list_spaces(space_type, max_size, location, max_price)


@router.post(
    "/spaces/{space_id}/rentals",
    status_code=201,
    responses={
        201: {"model": Rental, "description": "Solicitud registrada (&#x60;pending&#x60;); el espacio pasa a &#x60;requested&#x60;."},
        400: {"model": Error, "description": "El comentario supera los 500 caracteres."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "El espacio no está libre (RN-C4-01), es un escenario (RN-C4-03) o su evento no está publicado (RN-C4-06)."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Espacios"],
    summary="Solicitar el alquiler de un espacio",
    response_model_by_alias=True,
)
async def request_rental(
    space_id: Annotated[StrictStr, Field(description="Espacio.")] = Path(..., description="Espacio."),
    request_rental_request: Optional[RequestRentalRequest] = Body(None, description=""),
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Rental:
    """**Comunicación síncrona de tipo comando:** C8 → C4 · &#x60;POST /spaces/{space_id}/rentals&#x60; (I-10). El mensaje opcional del proveedor se reenvía a C4, que lo guarda en &#x60;provider_comment&#x60;.  **Roles permitidos:** provider."""
    if not BaseEspaciosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEspaciosApi.subclasses[0]().request_rental(space_id, request_rental_request)
