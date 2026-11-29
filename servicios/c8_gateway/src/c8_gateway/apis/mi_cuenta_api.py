# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c8_gateway.apis.mi_cuenta_api_base import BaseMiCuentaApi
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
from typing import List
from c8_gateway.models.error import Error
from c8_gateway.models.order import Order
from c8_gateway.models.rental_detail import RentalDetail
from c8_gateway.models.ticket import Ticket
from c8_gateway.models.user import User
from c8_gateway.models.user_update import UserUpdate
from c8_gateway.security_api import get_token_cookieAuth, get_token_bearerAuth

router = APIRouter()

ns_pkg = c8_gateway.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/me",
    responses={
        200: {"model": User, "description": "Perfil."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Mi cuenta"],
    summary="Mi perfil",
    response_model_by_alias=True,
)
async def get_me(
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> User:
    """**Comunicación síncrona de tipo consulta:** C8 → C1 · &#x60;GET /users/me&#x60; (I-02).  **Roles permitidos:** client, provider, admin."""
    if not BaseMiCuentaApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseMiCuentaApi.subclasses[0]().get_me()


@router.get(
    "/me/orders",
    responses={
        200: {"model": List[Order], "description": "Pedidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Mi cuenta"],
    summary="Mis pedidos de merchandising",
    response_model_by_alias=True,
)
async def get_my_orders(
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Order]:
    """**Comunicación síncrona de tipo consulta:** C8 → C6 · &#x60;GET /orders/me&#x60;.  **Roles permitidos:** client."""
    if not BaseMiCuentaApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseMiCuentaApi.subclasses[0]().get_my_orders()


@router.get(
    "/me/rentals",
    responses={
        200: {"model": List[RentalDetail], "description": "Solicitudes del proveedor, con los datos del espacio."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Mi cuenta"],
    summary="Mis solicitudes y alquileres",
    response_model_by_alias=True,
)
async def get_my_rentals(
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[RentalDetail]:
    """**Comunicación síncrona de tipo consulta:** C8 → C4 · &#x60;GET /rentals/me&#x60;.  **Roles permitidos:** provider."""
    if not BaseMiCuentaApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseMiCuentaApi.subclasses[0]().get_my_rentals()


@router.get(
    "/me/tickets",
    responses={
        200: {"model": List[Ticket], "description": "Entradas."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Mi cuenta"],
    summary="Mis entradas",
    response_model_by_alias=True,
)
async def get_my_tickets(
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Ticket]:
    """**Comunicación síncrona de tipo consulta:** C8 → C5 · &#x60;GET /tickets/me&#x60;.  **Roles permitidos:** client."""
    if not BaseMiCuentaApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseMiCuentaApi.subclasses[0]().get_my_tickets()


@router.patch(
    "/me",
    responses={
        200: {"model": User, "description": "Perfil actualizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Mi cuenta"],
    summary="Actualizar mi perfil",
    response_model_by_alias=True,
)
async def update_me(
    user_update: UserUpdate = Body(None, description=""),
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> User:
    """**Comunicación síncrona de tipo comando:** C8 → C1 · &#x60;PATCH /users/me&#x60; (I-02).  **Roles permitidos:** client, provider, admin."""
    if not BaseMiCuentaApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseMiCuentaApi.subclasses[0]().update_me(user_update)
