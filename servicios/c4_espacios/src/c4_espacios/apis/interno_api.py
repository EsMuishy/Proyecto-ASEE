# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c4_espacios.apis.interno_api_base import BaseInternoApi
import c4_espacios.impl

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

from c4_espacios.models.extra_models import TokenModel  # noqa: F401
from pydantic import Field, StrictStr
from typing import Any, List
from typing_extensions import Annotated
from c4_espacios.models.domain_event import DomainEvent
from c4_espacios.models.error import Error
from c4_espacios.models.space import Space
from c4_espacios.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c4_espacios.impl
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
    """Recibe EV-17 EventoCreado, EV-03 EventoPublicado y EV-15 EventoModificado de C2 y mantiene la réplica &#x60;event_refs&#x60; (&#x60;event_id&#x60;, &#x60;name&#x60;, &#x60;date&#x60;, &#x60;end_date&#x60;, &#x60;status&#x60;, &#x60;version&#x60;) y la caché &#x60;event_name&#x60; de los espacios del evento (memoria 5.4). EV-17 da de alta el borrador (ADR-16). Un cambio solo se aplica si su &#x60;aggregate_version&#x60; es mayor que la versión guardada; si no, se descarta y se responde igualmente 204 (ADR-17). Con &#x60;event_refs&#x60; C4 aplica la RN-C4-06 sin consultar a C2.  El sobre es el común de la memoria (6.4) y &#x60;type&#x60; determina el esquema de &#x60;data&#x60; (discriminador). Es una comunicación asíncrona por eventos: no hace llamadas síncronas a otros componentes.  **Uso interno:** solo acepta mensajes del publicador o del broker (memoria 7.2); no expuesto al cliente final a través del gateway."""
    if not BaseInternoApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseInternoApi.subclasses[0]().ingest_domain_event(domain_event)


@router.get(
    "/events/{event_id}/stages",
    responses={
        200: {"model": List[Space], "description": "Espacios de tipo escenario."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
    },
    tags=["Interno"],
    summary="Escenarios de un evento",
    response_model_by_alias=True,
)
async def list_event_stages(
    event_id: Annotated[StrictStr, Field(description="Evento (C2).")] = Path(..., description="Evento (C2)."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Space]:
    """Interacción I-05 (C2 → C4): C2 valida el escenario de una actuación (RN-C2-04). Incluye los escenarios de eventos en borrador, porque C2 admite actuaciones en &#x60;draft&#x60; (ADR-16). Si el evento no tiene escenarios devuelve una lista vacía, por eso no hay 404: los eventos pertenecen a C2. No requiere comunicación con otros componentes.  **Uso interno:** llamada entre componentes, no expuesta al cliente final a través del gateway."""
    if not BaseInternoApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseInternoApi.subclasses[0]().list_event_stages(event_id)
