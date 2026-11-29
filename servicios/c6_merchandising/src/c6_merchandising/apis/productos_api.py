# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c6_merchandising.apis.productos_api_base import BaseProductosApi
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
from pydantic import Field, StrictBool, StrictStr
from typing import Any, List, Optional
from typing_extensions import Annotated
from c6_merchandising.models.adjust_stock_request import AdjustStockRequest
from c6_merchandising.models.error import Error
from c6_merchandising.models.merch_category import MerchCategory
from c6_merchandising.models.merch_create import MerchCreate
from c6_merchandising.models.merch_item import MerchItem
from c6_merchandising.models.merch_update import MerchUpdate
from c6_merchandising.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c6_merchandising.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/merch/{merch_id}/stock",
    responses={
        200: {"model": MerchItem, "description": "Stock actualizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "El ajuste dejaría el stock en negativo."},
    },
    tags=["Productos"],
    summary="Ajustar el stock",
    response_model_by_alias=True,
)
async def adjust_stock(
    merch_id: Annotated[StrictStr, Field(description="Identificador del producto.")] = Path(..., description="Identificador del producto."),
    adjust_stock_request: AdjustStockRequest = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> MerchItem:
    """Suma (reposición) o resta (merma) unidades. Si el stock llega a 0 se publica EV-14. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseProductosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseProductosApi.subclasses[0]().adjust_stock(merch_id, adjust_stock_request)


@router.post(
    "/merch",
    status_code=201,
    responses={
        201: {"model": MerchItem, "description": "Producto creado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Productos"],
    summary="Crear un producto",
    response_model_by_alias=True,
)
async def create_merch(
    merch_create: MerchCreate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> MerchItem:
    """Da de alta un producto con su stock inicial. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseProductosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseProductosApi.subclasses[0]().create_merch(merch_create)


@router.delete(
    "/merch/{merch_id}",
    status_code=204,
    responses={
        204: {"description": "Eliminado."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Productos"],
    summary="Eliminar un producto",
    response_model_by_alias=True,
)
async def delete_merch(
    merch_id: Annotated[StrictStr, Field(description="Identificador del producto.")] = Path(..., description="Identificador del producto."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> None:
    """Elimina un producto de la tienda. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseProductosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseProductosApi.subclasses[0]().delete_merch(merch_id)


@router.get(
    "/merch/{merch_id}",
    responses={
        200: {"model": MerchItem, "description": "Producto."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Productos"],
    summary="Obtener un producto",
    response_model_by_alias=True,
)
async def get_merch(
    merch_id: Annotated[StrictStr, Field(description="Identificador del producto.")] = Path(..., description="Identificador del producto."),
) -> MerchItem:
    """Devuelve un producto a partir de su identificador. No requiere comunicación con otros componentes."""
    if not BaseProductosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseProductosApi.subclasses[0]().get_merch(merch_id)


@router.get(
    "/merch",
    responses={
        200: {"model": List[MerchItem], "description": "Productos."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
    },
    tags=["Productos"],
    summary="Listar productos",
    response_model_by_alias=True,
)
async def list_merch(
    category: Annotated[Optional[MerchCategory], Field(description="Filtra por categoría.")] = Query(None, description="Filtra por categoría.", alias="category"),
    in_stock: Annotated[Optional[bool], Field(description="Solo productos con stock.")] = Query(None, description="Solo productos con stock.", alias="in_stock"),
    limit: Annotated[Optional[Annotated[int, Field(le=100, ge=1)]], Field(description="Número máximo de resultados.")] = Query(50, description="Número máximo de resultados.", alias="limit", ge=1, le=100),
    offset: Annotated[Optional[Annotated[int, Field(ge=0)]], Field(description="Número de resultados a saltar (paginación).")] = Query(0, description="Número de resultados a saltar (paginación).", alias="offset", ge=0),
) -> List[MerchItem]:
    """Devuelve los productos de la tienda oficial, con la opción de filtrar por categoría. No requiere comunicación con otros componentes."""
    if not BaseProductosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseProductosApi.subclasses[0]().list_merch(category, in_stock, limit, offset)


@router.patch(
    "/merch/{merch_id}",
    responses={
        200: {"model": MerchItem, "description": "Producto actualizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Productos"],
    summary="Modificar un producto",
    response_model_by_alias=True,
)
async def update_merch(
    merch_id: Annotated[StrictStr, Field(description="Identificador del producto.")] = Path(..., description="Identificador del producto."),
    merch_update: MerchUpdate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> MerchItem:
    """Modifica los datos de un producto. El stock se cambia con &#x60;POST /merch/{merch_id}/stock&#x60;. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseProductosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseProductosApi.subclasses[0]().update_merch(merch_id, merch_update)
