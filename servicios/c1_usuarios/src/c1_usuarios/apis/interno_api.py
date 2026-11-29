# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c1_usuarios.apis.interno_api_base import BaseInternoApi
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
from c1_usuarios.models.token_verification import TokenVerification
from c1_usuarios.models.verified_identity import VerifiedIdentity


router = APIRouter()

ns_pkg = c1_usuarios.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/auth/verify",
    responses={
        200: {"model": VerifiedIdentity, "description": "Token válido. Devuelve la identidad del usuario (dado de alta si no existía)."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "El ID token no es válido o ha caducado."},
    },
    tags=["Interno"],
    summary="Verificar un ID token recibido como Bearer",
    response_model_by_alias=True,
)
async def verify_bearer_token(
    token_verification: TokenVerification = Body(None, description=""),
) -> VerifiedIdentity:
    """Variante de I-01 (C8 → C1) para la API JSON con &#x60;Authorization: Bearer &lt;ID token&gt;&#x60;. **No se invoca en cada petición:** C8 verifica el token localmente con las claves públicas de Google y toma el rol del claim &#x60;role&#x60; (RN-C8-05, ADR-15). Solo lo llama una vez, cuando el token **no trae el claim** porque el usuario se acaba de registrar desde la app: C1 verifica el token, lo da de alta con rol &#x60;client&#x60; si no existe, fija el claim (I-16) y escribe EV-01 en el outbox, igual que &#x60;POST /auth/session&#x60;, pero sin que C8 cree sesión. La app debe refrescar después su ID token para recibir el claim. No llama a otros componentes del sistema, solo al servicio externo Firebase Authentication.  **Uso interno:** llamada entre componentes, no expuesta al cliente final a través del gateway."""
    if not BaseInternoApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseInternoApi.subclasses[0]().verify_bearer_token(token_verification)
