# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c3_catalogo.apis.interno_api_base import BaseInternoApi
import c3_catalogo.impl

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

from c3_catalogo.models.extra_models import TokenModel  # noqa: F401
from pydantic import Field, StrictStr
from typing import Any
from typing_extensions import Annotated
from c3_catalogo.models.artist_validation import ArtistValidation
from c3_catalogo.models.domain_event import DomainEvent
from c3_catalogo.models.error import Error
from c3_catalogo.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c3_catalogo.impl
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
    """Recibe EV-04 SlotProgramado y EV-05 SlotModificado de C2 y mantiene la réplica &#x60;artist_slots&#x60; (ADR-10), con una entrada por actuación &#x60;slot_id → {status, version}&#x60;:  - EV-04 añade la entrada en el artista con el estado y la versión del slot. - EV-05 actualiza el estado de la entrada (&#x60;scheduled&#x60;, &#x60;confirmed&#x60; o &#x60;cancelled&#x60;). Si trae &#x60;previous_artist_id&#x60;, además marca el slot como &#x60;moved&#x60; en el artista anterior con la misma versión, de modo que un mensaje antiguo no lo reactive (RN-C3-04). - Un cambio solo se aplica si su &#x60;aggregate_version&#x60; es mayor que la versión guardada para ese slot; si no, se descarta y se responde igualmente 204 (duplicado o desordenado, ADR-17).  Con esa réplica C3 decide si puede archivar un artista sin consultar a C2 (RN-C3-02). El sobre es el común de la memoria (6.4) y &#x60;type&#x60; determina el esquema de &#x60;data&#x60; (discriminador). Es una comunicación asíncrona por eventos: no hace llamadas síncronas a otros componentes.  **Uso interno:** solo acepta mensajes del publicador o del broker (memoria 7.2); no expuesto al cliente final a través del gateway."""
    if not BaseInternoApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseInternoApi.subclasses[0]().ingest_domain_event(domain_event)


@router.get(
    "/artists/{artist_id}/validation",
    responses={
        200: {"model": ArtistValidation, "description": "Resultado de la validación."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
    },
    tags=["Interno"],
    summary="Validar un artista",
    response_model_by_alias=True,
)
async def validate_artist(
    artist_id: Annotated[StrictStr, Field(description="Identificador del artista que se quiere validar.")] = Path(..., description="Identificador del artista que se quiere validar."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> ArtistValidation:
    """Interacción I-06 (C2 → C3): C2 la usa al programar o modificar una actuación. Devuelve &#x60;exists: true&#x60; solo si el artista existe y está &#x60;active&#x60; (RN-C3-03); si no existe o está archivado responde 200 con &#x60;exists: false&#x60;, por eso no hay 404. No requiere comunicación con otros componentes.  **Uso interno:** llamada entre componentes, no expuesta al cliente final a través del gateway."""
    if not BaseInternoApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseInternoApi.subclasses[0]().validate_artist(artist_id)
