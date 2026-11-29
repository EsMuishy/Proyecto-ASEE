# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c5_entradas.apis.interno_api_base import BaseInternoApi
import c5_entradas.impl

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

from c5_entradas.models.extra_models import TokenModel  # noqa: F401
from typing import Any
from c5_entradas.models.domain_event import DomainEvent
from c5_entradas.models.error import Error
from c5_entradas.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c5_entradas.impl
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
    summary="Recibir un evento de dominio para la réplica local",
    response_model_by_alias=True,
)
async def ingest_domain_event(
    domain_event: DomainEvent = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> None:
    """Recibe EV-17 EventoCreado, EV-03 EventoPublicado y EV-15 EventoModificado de C2 y mantiene la réplica &#x60;event_refs&#x60; (ADR-14), con la misma estructura que la de C4. EV-17 da de alta el borrador para poder preparar abonos (ADR-16). Un cambio solo se aplica si su &#x60;aggregate_version&#x60; es mayor que la versión guardada; si no, se descarta y se responde igualmente 204 (ADR-17). Un cambio posterior de la fecha del evento **no** modifica la copia &#x60;event_date&#x60; de las entradas ya vendidas, que es histórica (memoria 5.4).  El sobre es el común de la memoria (6.4) y &#x60;type&#x60; determina el esquema de &#x60;data&#x60; (discriminador). Es una comunicación asíncrona por eventos: no hace llamadas síncronas a otros componentes.  **Uso interno:** solo acepta mensajes del publicador o del broker (memoria 7.2); no expuesto al cliente final a través del gateway."""
    if not BaseInternoApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseInternoApi.subclasses[0]().ingest_domain_event(domain_event)
