# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c8_gateway.apis.autenticacin_api_base import BaseAutenticacinApi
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
from typing import Any
from c8_gateway.models.demo_login_request import DemoLoginRequest
from c8_gateway.models.error import Error
from c8_gateway.models.login_request import LoginRequest
from c8_gateway.models.login_result import LoginResult


router = APIRouter()

ns_pkg = c8_gateway.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/auth/demo-session",
    responses={
        200: {"model": LoginResult, "description": "Sesión creada. Se envía la cookie &#x60;session_id&#x60;."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        404: {"model": Error, "description": "El sistema no está en modo demostración: la operación no existe."},
    },
    tags=["Autenticación"],
    summary="Iniciar sesión de demostración",
    response_model_by_alias=True,
)
async def demo_login(
    demo_login_request: DemoLoginRequest = Body(None, description=""),
) -> LoginResult:
    """Entra como &#x60;demo_client&#x60;, &#x60;demo_provider&#x60; o &#x60;demo_admin&#x60; sin credenciales. **Solo existe en modo demostración**, con datos en memoria y sin conexión (RNF-04, QAS-08); en el despliegue con Firebase no está disponible y responde 404, de modo que no es una puerta trasera sobre datos reales (RN-C8-06, ADR-09). No requiere comunicación con otros componentes."""
    if not BaseAutenticacinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAutenticacinApi.subclasses[0]().demo_login(demo_login_request)


@router.post(
    "/auth/session",
    responses={
        200: {"model": LoginResult, "description": "Sesión creada. Se envía la cookie &#x60;session_id&#x60;."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "El ID token no es válido o ha caducado."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Autenticación"],
    summary="Iniciar sesión con Firebase",
    response_model_by_alias=True,
)
async def login(
    login_request: LoginRequest = Body(None, description=""),
) -> LoginResult:
    """Recibe el ID token obtenido en el navegador con Firebase Authentication. La cookie de sesión que se devuelve solo contiene un token aleatorio, ningún dato del usuario (RN-C8-03).  **Comunicación síncrona de tipo comando:** C8 → C1 · &#x60;POST /auth/session&#x60; (I-01). C1 verifica el token y, si el usuario no existía, lo da de alta."""
    if not BaseAutenticacinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAutenticacinApi.subclasses[0]().login(login_request)


@router.delete(
    "/auth/session",
    status_code=204,
    responses={
        204: {"description": "Sesión cerrada y cookie eliminada."},
        500: {"model": Error, "description": "Error inesperado del servidor."},
    },
    tags=["Autenticación"],
    summary="Cerrar sesión",
    response_model_by_alias=True,
)
async def logout(
) -> None:
    """No requiere comunicación con otros componentes."""
    if not BaseAutenticacinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAutenticacinApi.subclasses[0]().logout()
