# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c8_gateway.apis.interno_api_base import BaseInternoApi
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
from c8_gateway.models.domain_event import DomainEvent
from c8_gateway.models.error import Error
from c8_gateway.security_api import get_token_brokerAuth

router = APIRouter()

ns_pkg = c8_gateway.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/domain-events",
    status_code=204,
    responses={
        204: {"description": "Evento aceptado (memoria, Anexo B). También se responde 204 si era un duplicado o una versión ya aplicada: la operación es idempotente y el publicador no debe reintentar."},
        400: {"model": Error, "description": "El sobre no es válido, el tipo de evento no lo consume este componente o la versión del contrato no está soportada."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
    },
    tags=["Interno"],
    summary="Recibir un evento de dominio",
    response_model_by_alias=True,
)
async def ingest_domain_event(
    domain_event: DomainEvent = Body(None, description=""),
    token_brokerAuth: TokenModel = Security(
        get_token_brokerAuth
    ),
) -> None:
    """Recibe EV-02 RolCambiado de C1. Borra todas las sesiones del usuario mediante el índice &#x60;user_sessions&#x60; y registra en &#x60;role_revocations&#x60; el instante del cambio (&#x60;occurred_at&#x60;), la versión del usuario y una caducidad de una hora: hasta entonces se rechaza con 401 cualquier Bearer cuyo &#x60;iat&#x60; sea anterior (RN-C8-04, RN-C8-05). Su siguiente petición le obliga a autenticarse con el rol nuevo. Un mensaje con versión menor o igual a la guardada se descarta y se responde igualmente 204 (ADR-17).  Es una comunicación asíncrona por eventos: no hace llamadas síncronas a otros componentes.  **Uso interno:** solo accesible desde la red interna para el publicador o el broker (memoria 7.2)."""
    if not BaseInternoApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseInternoApi.subclasses[0]().ingest_domain_event(domain_event)
