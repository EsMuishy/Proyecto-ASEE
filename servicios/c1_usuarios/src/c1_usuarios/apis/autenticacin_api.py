# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c1_usuarios.apis.autenticacin_api_base import BaseAutenticacinApi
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
from c1_usuarios.models.error import Error
from c1_usuarios.models.session_info import SessionInfo
from c1_usuarios.models.token_verification import TokenVerification


router = APIRouter()

ns_pkg = c1_usuarios.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/auth/session",
    responses={
        200: {"model": SessionInfo, "description": "Token válido. Devuelve la identidad y el rol."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "El ID token no es válido o ha caducado."},
    },
    tags=["Autenticación"],
    summary="Verificar un ID token y abrir sesión",
    response_model_by_alias=True,
)
async def verify_token(
    token_verification: TokenVerification = Body(None, description=""),
) -> SessionInfo:
    """Interacción I-01 (C8 → C1) en el inicio de sesión web. Verifica con el Admin SDK el ID token emitido por Firebase Authentication. Si el usuario no existe se da de alta con rol &#x60;client&#x60; y &#x60;version: 1&#x60;, se escribe EV-01 en el outbox y se fija el claim &#x60;role &#x3D; client&#x60; en Firebase Authentication (RN-C1-01, I-16). No llama a otros componentes del sistema, solo al servicio externo Firebase Authentication."""
    if not BaseAutenticacinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAutenticacinApi.subclasses[0]().verify_token(token_verification)
