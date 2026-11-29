# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c8_gateway.apis.sistema_api_base import BaseSistemaApi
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
from c8_gateway.models.error import Error
from c8_gateway.models.status import Status


router = APIRouter()

ns_pkg = c8_gateway.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/status",
    responses={
        200: {"model": Status, "description": "Estado."},
        500: {"model": Error, "description": "Error inesperado del servidor."},
    },
    tags=["Sistema"],
    summary="Estado del servicio",
    response_model_by_alias=True,
)
async def get_status(
) -> Status:
    """C8 pregunta a cada microservicio (C1 a C7) si responde y lo devuelve en el campo services; no necesita sesión."""
    if not BaseSistemaApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseSistemaApi.subclasses[0]().get_status()
