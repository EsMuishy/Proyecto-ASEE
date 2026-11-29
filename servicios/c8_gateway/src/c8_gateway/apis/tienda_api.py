# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c8_gateway.apis.tienda_api_base import BaseTiendaApi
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
from c8_gateway.models.merch_item import MerchItem
from c8_gateway.models.order import Order
from c8_gateway.models.order_create import OrderCreate
from c8_gateway.models.ticket import Ticket
from c8_gateway.models.ticket_purchase import TicketPurchase
from c8_gateway.security_api import get_token_cookieAuth, get_token_bearerAuth

router = APIRouter()

ns_pkg = c8_gateway.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/tickets",
    status_code=201,
    responses={
        201: {"model": Ticket, "description": "Entrada comprada."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El abono no existe."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Tienda"],
    summary="Comprar una entrada",
    response_model_by_alias=True,
)
async def buy_ticket(
    ticket_purchase: TicketPurchase = Body(None, description=""),
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Ticket:
    """**Comunicación síncrona de tipo comando:** C8 → C5 · &#x60;POST /tickets&#x60; (I-09).  **Roles permitidos:** client."""
    if not BaseTiendaApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseTiendaApi.subclasses[0]().buy_ticket(ticket_purchase)


@router.post(
    "/orders",
    status_code=201,
    responses={
        201: {"model": Order, "description": "Pedido realizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El producto no existe."},
        500: {"model": Error, "description": "Error inesperado del servidor."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Tienda"],
    summary="Comprar merchandising",
    response_model_by_alias=True,
)
async def create_order(
    order_create: OrderCreate = Body(None, description=""),
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Order:
    """**Comunicación síncrona de tipo comando:** C8 → C6 · &#x60;POST /orders&#x60; (I-11).  **Roles permitidos:** client."""
    if not BaseTiendaApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseTiendaApi.subclasses[0]().create_order(order_create)


@router.get(
    "/merch",
    responses={
        200: {"model": List[MerchItem], "description": "Productos."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Tienda"],
    summary="Listar productos de merchandising",
    response_model_by_alias=True,
)
async def list_merch(
) -> List[MerchItem]:
    """**Comunicación síncrona de tipo consulta:** C8 → C6 · &#x60;GET /merch&#x60;."""
    if not BaseTiendaApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseTiendaApi.subclasses[0]().list_merch()


@router.post(
    "/tickets/{ticket_id}/cancellation",
    responses={
        200: {"model": Ticket, "description": "Cancelación solicitada."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "La entrada no existe o no es tuya."},
        409: {"model": Error, "description": "La entrada no está activa."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Tienda"],
    summary="Solicitar la cancelación de una entrada",
    response_model_by_alias=True,
)
async def request_cancellation(
    ticket_id: Annotated[StrictStr, Field(description="Entrada.")] = Path(..., description="Entrada."),
    token_cookieAuth: TokenModel = Security(
        get_token_cookieAuth
    ),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Ticket:
    """**Comunicación síncrona de tipo comando:** C8 → C5 · &#x60;POST /tickets/{ticket_id}/cancellation&#x60;.  **Roles permitidos:** client."""
    if not BaseTiendaApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseTiendaApi.subclasses[0]().request_cancellation(ticket_id)
