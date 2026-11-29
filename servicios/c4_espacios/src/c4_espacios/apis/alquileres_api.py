# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c4_espacios.apis.alquileres_api_base import BaseAlquileresApi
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
from typing import List, Optional
from typing_extensions import Annotated
from c4_espacios.models.error import Error
from c4_espacios.models.rental import Rental
from c4_espacios.models.rental_detail import RentalDetail
from c4_espacios.models.rental_status import RentalStatus
from c4_espacios.models.request_rental_request import RequestRentalRequest
from c4_espacios.models.resolution import Resolution
from c4_espacios.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c4_espacios.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/rentals/{rental_id}",
    responses={
        200: {"model": RentalDetail, "description": "Solicitud."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Alquileres"],
    summary="Obtener una solicitud",
    response_model_by_alias=True,
)
async def get_rental(
    rental_id: Annotated[StrictStr, Field(description="Identificador de la solicitud.")] = Path(..., description="Identificador de la solicitud."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> RentalDetail:
    """Accesible para el proveedor que la hizo y para el administrador. No requiere comunicación con otros componentes.  **Roles permitidos:** provider, admin."""
    if not BaseAlquileresApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAlquileresApi.subclasses[0]().get_rental(rental_id)


@router.get(
    "/rentals/me",
    responses={
        200: {"model": List[RentalDetail], "description": "Solicitudes del proveedor autenticado."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Alquileres"],
    summary="Mis solicitudes y alquileres",
    response_model_by_alias=True,
)
async def list_my_rentals(
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[RentalDetail]:
    """Devuelve las solicitudes y los alquileres del proveedor autenticado. No requiere comunicación con otros componentes.  **Roles permitidos:** provider."""
    if not BaseAlquileresApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAlquileresApi.subclasses[0]().list_my_rentals()


@router.get(
    "/rentals",
    responses={
        200: {"model": List[RentalDetail], "description": "Solicitudes."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Alquileres"],
    summary="Listar solicitudes de alquiler",
    response_model_by_alias=True,
)
async def list_rentals(
    status: Annotated[Optional[RentalStatus], Field(description="Estado de la solicitud.")] = Query(None, description="Estado de la solicitud.", alias="status"),
    event_id: Annotated[Optional[StrictStr], Field(description="Evento.")] = Query(None, description="Evento.", alias="event_id"),
    limit: Annotated[Optional[Annotated[int, Field(le=100, ge=1)]], Field(description="Número máximo de resultados.")] = Query(50, description="Número máximo de resultados.", alias="limit", ge=1, le=100),
    offset: Annotated[Optional[Annotated[int, Field(ge=0)]], Field(description="Número de resultados a saltar (paginación).")] = Query(0, description="Número de resultados a saltar (paginación).", alias="offset", ge=0),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[RentalDetail]:
    """Devuelve las solicitudes de alquiler, con la opción de filtrar por estado (p. ej. las pendientes de resolver). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseAlquileresApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAlquileresApi.subclasses[0]().list_rentals(status, event_id, limit, offset)


@router.post(
    "/spaces/{space_id}/rentals",
    status_code=201,
    responses={
        201: {"model": Rental, "description": "Solicitud creada."},
        400: {"model": Error, "description": "El comentario supera los 500 caracteres."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "El espacio no está libre (RN-C4-01), es un escenario y no se alquila (RN-C4-03), o su evento no está publicado según &#x60;event_refs&#x60; (RN-C4-06)."},
    },
    tags=["Alquileres"],
    summary="Solicitar el alquiler de un espacio",
    response_model_by_alias=True,
)
async def request_rental(
    space_id: Annotated[StrictStr, Field(description="Identificador del espacio.")] = Path(..., description="Identificador del espacio."),
    request_rental_request: Optional[RequestRentalRequest] = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Rental:
    """Solo proveedores (RN-C4-02) y solo espacios &#x60;free&#x60; (RN-C4-01) de eventos &#x60;published&#x60; según &#x60;event_refs&#x60; (RN-C4-06): en borrador o finalizados no se admiten solicitudes. Los escenarios no se alquilan (RN-C4-03). Crea el &#x60;Rental&#x60; en estado &#x60;pending&#x60;, con el mensaje opcional del proveedor en &#x60;provider_comment&#x60;, y pasa el espacio a &#x60;requested&#x60; en la misma transacción (RN-C4-05). Publica EV-07. Si dos proveedores solicitan a la vez el mismo espacio, la transacción de uno de ellos falla con 409 (RN-C4-05).  El rol del solicitante se toma del contexto de seguridad que envía C8 (ADR-11), así que no requiere comunicación con otros componentes. C8 la invoca en la interacción I-10.  **Roles permitidos:** provider."""
    if not BaseAlquileresApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAlquileresApi.subclasses[0]().request_rental(space_id, request_rental_request)


@router.post(
    "/rentals/{rental_id}/resolution",
    responses={
        200: {"model": RentalDetail, "description": "Solicitud resuelta."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "La solicitud ya estaba resuelta."},
    },
    tags=["Alquileres"],
    summary="Aprobar o rechazar una solicitud",
    response_model_by_alias=True,
)
async def resolve_rental(
    rental_id: Annotated[StrictStr, Field(description="Identificador de la solicitud.")] = Path(..., description="Identificador de la solicitud."),
    resolution: Resolution = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> RentalDetail:
    """Aprobar: espacio &#x60;rented&#x60; y EV-08. Rechazar: espacio &#x60;free&#x60;, &#x60;rented_by&#x60; vacío (RN-C4-04) y EV-09. El &#x60;Rental&#x60; (con &#x60;resolved_at&#x60; y &#x60;resolved_by&#x60; tomado del contexto de seguridad), la proyección del espacio y el evento del outbox se escriben en la misma transacción (RN-C4-05). No se resuelven solicitudes de eventos &#x60;finished&#x60;. C8 la invoca en la interacción I-10. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseAlquileresApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAlquileresApi.subclasses[0]().resolve_rental(rental_id, resolution)
