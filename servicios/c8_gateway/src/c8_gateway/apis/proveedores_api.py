# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c8_gateway.apis.proveedores_api_base import BaseProveedoresApi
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
from c8_gateway.models.provider_public import ProviderPublic


router = APIRouter()

ns_pkg = c8_gateway.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/providers",
    responses={
        200: {"model": List[ProviderPublic], "description": "Proveedores."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Proveedores"],
    summary="Listar proveedores",
    response_model_by_alias=True,
)
async def list_providers(
) -> List[ProviderPublic]:
    """**Comunicación síncrona de tipo consulta:** C8 → C1 · &#x60;GET /providers&#x60;."""
    if not BaseProveedoresApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseProveedoresApi.subclasses[0]().list_providers()
