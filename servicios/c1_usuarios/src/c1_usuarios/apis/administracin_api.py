# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c1_usuarios.apis.administracin_api_base import BaseAdministracinApi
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
from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c1_usuarios.models.error import Error
from c1_usuarios.models.role import Role
from c1_usuarios.models.role_change import RoleChange
from c1_usuarios.models.user import User
from c1_usuarios.models.user_summary import UserSummary
from c1_usuarios.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c1_usuarios.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.patch(
    "/users/{user_id}/role",
    responses={
        200: {"model": User, "description": "Rol actualizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "Un administrador no puede quitarse su propio rol."},
    },
    tags=["Administración"],
    summary="Cambiar el rol de un usuario",
    response_model_by_alias=True,
)
async def change_user_role(
    user_id: Annotated[StrictStr, Field(description="UID de Firebase del usuario.")] = Path(..., description="UID de Firebase del usuario."),
    role_change: RoleChange = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> User:
    """Interacción I-15 (C8 → C1). Solo el administrador (RN-C1-02). Secuencia (RN-C1-05, escenario E-05 de la memoria):  1. En una transacción guarda el rol nuevo, incrementa &#x60;version&#x60; y escribe EV-02 RolCambiado en &#x60;outbox_c1&#x60;. 2. Fija el claim &#x60;role&#x60; en Firebase Authentication y revoca los tokens de refresco del usuario (I-16), para que la app tenga que obtener un ID token nuevo con el rol actualizado. 3. Al recibir EV-02, C8 borra las sesiones del usuario y registra la revocación: rechaza durante una hora cualquier Bearer emitido antes del cambio (RN-C8-04, RN-C8-05, QAS-03).  Si Firebase Authentication no responde en el paso 2, el rol ya está guardado y EV-02 invalida igualmente las sesiones web; la actualización del claim y la revocación se reintentan hasta completarse (son idempotentes).  **Roles permitidos:** admin."""
    if not BaseAdministracinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAdministracinApi.subclasses[0]().change_user_role(user_id, role_change)


@router.get(
    "/users/{user_id}",
    responses={
        200: {"model": User, "description": "Usuario."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Administración"],
    summary="Obtener un usuario",
    response_model_by_alias=True,
)
async def get_user(
    user_id: Annotated[StrictStr, Field(description="UID de Firebase del usuario.")] = Path(..., description="UID de Firebase del usuario."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> User:
    """Devuelve los datos de un usuario a partir de su identificador. Además del administrador (a través de &#x60;GET /admin/users&#x60; del gateway), la usa C8 internamente para componer respuestas que necesitan datos de un usuario (memoria, ficha de C1: operación interna). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseAdministracinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAdministracinApi.subclasses[0]().get_user(user_id)


@router.get(
    "/users",
    responses={
        200: {"model": List[UserSummary], "description": "Usuarios."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Administración"],
    summary="Listar usuarios",
    response_model_by_alias=True,
)
async def list_users(
    role: Annotated[Optional[Role], Field(description="Filtra por rol.")] = Query(None, description="Filtra por rol.", alias="role"),
    q: Annotated[Optional[StrictStr], Field(description="Busca por nombre o email.")] = Query(None, description="Busca por nombre o email.", alias="q"),
    limit: Annotated[Optional[Annotated[int, Field(le=100, ge=1)]], Field(description="Número máximo de resultados.")] = Query(50, description="Número máximo de resultados.", alias="limit", ge=1, le=100),
    offset: Annotated[Optional[Annotated[int, Field(ge=0)]], Field(description="Número de resultados a saltar (paginación).")] = Query(0, description="Número de resultados a saltar (paginación).", alias="offset", ge=0),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[UserSummary]:
    """Devuelve todos los usuarios registrados, con la opción de filtrar por rol. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseAdministracinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAdministracinApi.subclasses[0]().list_users(role, q, limit, offset)
