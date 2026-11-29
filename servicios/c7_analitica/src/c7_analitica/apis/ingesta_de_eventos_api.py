# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c7_analitica.apis.ingesta_de_eventos_api_base import BaseIngestaDeEventosApi
import c7_analitica.impl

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

from c7_analitica.models.extra_models import TokenModel  # noqa: F401
from typing import Any
from c7_analitica.models.domain_event import DomainEvent
from c7_analitica.models.error import Error
from c7_analitica.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c7_analitica.impl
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
    tags=["Ingesta de eventos"],
    summary="Recibir un evento de dominio",
    response_model_by_alias=True,
)
async def ingest_domain_event(
    domain_event: DomainEvent = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> None:
    """Punto de entrada de los eventos publicados por C1–C6 (suscripción *push* del broker). El sobre es el común de la memoria (6.4) y &#x60;type&#x60; determina el esquema de &#x60;data&#x60; (discriminador). Es idempotente: si &#x60;event_uuid&#x60; ya se procesó responde 204 y no vuelve a contarlo (RN-C7-02); así el publicador, que entrega al menos una vez, puede reintentar sin duplicar métricas. Al recibir EV-16 con &#x60;recommendations_opt_in: false&#x60; borra la afinidad del usuario (RN-C7-05). Es una comunicación asíncrona por eventos: no hace llamadas síncronas a otros componentes.  **Uso interno:** solo acepta mensajes del publicador o del broker (memoria 7.2), no expuesta al cliente final a través del gateway."""
    if not BaseIngestaDeEventosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseIngestaDeEventosApi.subclasses[0]().ingest_domain_event(domain_event)
