# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c8_gateway.apis.administracin_api_base import BaseAdministracinApi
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
from c8_gateway.models.error import Error
from c8_gateway.models.rental_detail import RentalDetail
from c8_gateway.models.resolution import Resolution
from c8_gateway.models.stats_summary import StatsSummary
from c8_gateway.models.ticket import Ticket
from c8_gateway.models.user_summary import UserSummary
from c8_gateway.security_api import get_token_cookieAuth, get_token_bearerAuth

router = APIRouter()

ns_pkg = c8_gateway.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/admin/cancellations",
    responses={
        200: {"model": List[Ticket], "description": "Entradas con cancelación solicitada."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Administración"],
    summary="Cancelaciones pendientes",
    response_model_by_alias=True,
)
async def admin_list_cancellations(
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Ticket]:
    """**Comunicación síncrona de tipo consulta:** C8 → C5 · &#x60;GET /cancellations&#x60;.  **Roles permitidos:** admin."""
    if not BaseAdministracinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAdministracinApi.subclasses[0]().admin_list_cancellations()


@router.get(
    "/admin/rentals",
    responses={
        200: {"model": List[RentalDetail], "description": "Solicitudes pendientes de resolver, con los datos del espacio."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Administración"],
    summary="Alquileres pendientes",
    response_model_by_alias=True,
)
async def admin_list_rentals(
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[RentalDetail]:
    """**Comunicación síncrona de tipo consulta:** C8 → C4 · &#x60;GET /rentals?status&#x3D;pending&#x60;.  **Roles permitidos:** admin."""
    if not BaseAdministracinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAdministracinApi.subclasses[0]().admin_list_rentals()


@router.get(
    "/admin/users",
    responses={
        200: {"model": List[UserSummary], "description": "Usuarios."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Administración"],
    summary="Listar usuarios",
    response_model_by_alias=True,
)
async def admin_list_users(
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[UserSummary]:
    """**Comunicación síncrona de tipo consulta:** C8 → C1 · &#x60;GET /users&#x60;.  **Roles permitidos:** admin."""
    if not BaseAdministracinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAdministracinApi.subclasses[0]().admin_list_users()


@router.post(
    "/admin/cancellations/{ticket_id}/resolution",
    responses={
        200: {"model": Ticket, "description": "Entrada tras la resolución."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "La entrada no tiene una cancelación pendiente."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Administración"],
    summary="Resolver una cancelación",
    response_model_by_alias=True,
)
async def admin_resolve_cancellation(
    ticket_id: Annotated[StrictStr, Field(description="Entrada.")] = Path(..., description="Entrada."),
    resolution: Resolution = Body(None, description=""),
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Ticket:
    """**Comunicación síncrona de tipo comando:** C8 → C5 · &#x60;POST /tickets/{ticket_id}/cancellation/resolution&#x60;.  **Roles permitidos:** admin."""
    if not BaseAdministracinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAdministracinApi.subclasses[0]().admin_resolve_cancellation(ticket_id, resolution)


@router.post(
    "/admin/rentals/{rental_id}/resolution",
    responses={
        200: {"model": RentalDetail, "description": "Solicitud tras la resolución, con el espacio actualizado (&#x60;rented&#x60; o &#x60;free&#x60;)."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "La solicitud no está pendiente o su evento ha finalizado."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Administración"],
    summary="Resolver un alquiler",
    response_model_by_alias=True,
)
async def admin_resolve_rental(
    rental_id: Annotated[StrictStr, Field(description="Solicitud de alquiler (C4).")] = Path(..., description="Solicitud de alquiler (C4)."),
    resolution: Resolution = Body(None, description=""),
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> RentalDetail:
    """**Comunicación síncrona de tipo comando:** C8 → C4 · &#x60;POST /rentals/{rental_id}/resolution&#x60; (I-10). Se resuelve por &#x60;rental_id&#x60; porque &#x60;rentals&#x60; es la fuente de verdad del alquiler (RN-C4-05); el &#x60;user_id&#x60; del administrador viaja en el contexto de seguridad y C4 lo guarda en &#x60;resolved_by&#x60;.  **Roles permitidos:** admin."""
    if not BaseAdministracinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAdministracinApi.subclasses[0]().admin_resolve_rental(rental_id, resolution)


@router.get(
    "/stats",
    responses={
        200: {"model": StatsSummary, "description": "Resumen de estadísticas."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Administración"],
    summary="Estadísticas globales",
    response_model_by_alias=True,
)
async def get_stats(
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> StatsSummary:
    """**Comunicación síncrona de tipo consulta:** C8 → C7 · &#x60;GET /stats/summary&#x60; (I-13).  **Roles permitidos:** admin."""
    if not BaseAdministracinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAdministracinApi.subclasses[0]().get_stats()
