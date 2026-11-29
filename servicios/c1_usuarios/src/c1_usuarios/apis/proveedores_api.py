# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c1_usuarios.apis.proveedores_api_base import BaseProveedoresApi
import c1_usuarios.impl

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

from c1_usuarios.models.extra_models import TokenModel  # noqa: F401
from pydantic import Field
from typing import List, Optional
from typing_extensions import Annotated
from c1_usuarios.models.error import Error
from c1_usuarios.models.provider_public import ProviderPublic
from c1_usuarios.models.service_type import ServiceType


router = APIRouter()

ns_pkg = c1_usuarios.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/providers",
    responses={
        200: {"model": List[ProviderPublic], "description": "Proveedores."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
    },
    tags=["Proveedores"],
    summary="Listar proveedores (datos públicos)",
    response_model_by_alias=True,
)
async def list_providers(
    service_type: Annotated[Optional[ServiceType], Field(description="Filtra por tipo de servicio.")] = Query(None, description="Filtra por tipo de servicio.", alias="service_type"),
    limit: Annotated[Optional[Annotated[int, Field(le=100, ge=1)]], Field(description="Número máximo de resultados.")] = Query(50, description="Número máximo de resultados.", alias="limit", ge=1, le=100),
    offset: Annotated[Optional[Annotated[int, Field(ge=0)]], Field(description="Número de resultados a saltar (paginación).")] = Query(0, description="Número de resultados a saltar (paginación).", alias="offset", ge=0),
) -> List[ProviderPublic]:
    """Solo expone nombre, tipo y descripción del servicio (RN-C1-04). No requiere comunicación con otros componentes."""
    if not BaseProveedoresApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseProveedoresApi.subclasses[0]().list_providers(service_type, limit, offset)
