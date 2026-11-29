# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c6_merchandising.apis.pedidos_api_base import BasePedidosApi
import c6_merchandising.impl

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

from c6_merchandising.models.extra_models import TokenModel  # noqa: F401
from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c6_merchandising.models.error import Error
from c6_merchandising.models.order import Order
from c6_merchandising.models.order_create import OrderCreate
from c6_merchandising.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c6_merchandising.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/orders",
    status_code=201,
    responses={
        201: {"model": Order, "description": "Pedido realizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El producto no existe."},
        409: {"model": Error, "description": "Stock insuficiente."},
    },
    tags=["Pedidos"],
    summary="Realizar un pedido",
    response_model_by_alias=True,
)
async def create_order(
    order_create: OrderCreate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Order:
    """C8 la invoca en la interacción I-11. Solo clientes (RN-C6-03), según el rol del contexto de seguridad (ADR-11), y con al menos una unidad (RN-C6-01). El pedido, el descuento de stock y EV-13 (y EV-14 si el stock llega a 0) se escriben en la misma transacción (RN-C6-02); si no hay stock suficiente responde 409 y no se escribe nada. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
    if not BasePedidosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePedidosApi.subclasses[0]().create_order(order_create)


@router.get(
    "/orders/{order_id}",
    responses={
        200: {"model": Order, "description": "Pedido."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Pedidos"],
    summary="Obtener un pedido",
    response_model_by_alias=True,
)
async def get_order(
    order_id: Annotated[StrictStr, Field(description="Identificador del pedido.")] = Path(..., description="Identificador del pedido."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Order:
    """Solo el propietario o un administrador. No requiere comunicación con otros componentes.  **Roles permitidos:** client, admin."""
    if not BasePedidosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePedidosApi.subclasses[0]().get_order(order_id)


@router.get(
    "/orders/me",
    responses={
        200: {"model": List[Order], "description": "Pedidos del usuario autenticado."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Pedidos"],
    summary="Mis pedidos",
    response_model_by_alias=True,
)
async def list_my_orders(
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Order]:
    """Devuelve los pedidos del cliente autenticado. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
    if not BasePedidosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePedidosApi.subclasses[0]().list_my_orders()


@router.get(
    "/orders",
    responses={
        200: {"model": List[Order], "description": "Pedidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Pedidos"],
    summary="Listar todos los pedidos",
    response_model_by_alias=True,
)
async def list_orders(
    merch_id: Annotated[Optional[StrictStr], Field(description="Producto.")] = Query(None, description="Producto.", alias="merch_id"),
    limit: Annotated[Optional[Annotated[int, Field(le=100, ge=1)]], Field(description="Número máximo de resultados.")] = Query(50, description="Número máximo de resultados.", alias="limit", ge=1, le=100),
    offset: Annotated[Optional[Annotated[int, Field(ge=0)]], Field(description="Número de resultados a saltar (paginación).")] = Query(0, description="Número de resultados a saltar (paginación).", alias="offset", ge=0),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Order]:
    """Devuelve todos los pedidos de la tienda. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BasePedidosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePedidosApi.subclasses[0]().list_orders(merch_id, limit, offset)
