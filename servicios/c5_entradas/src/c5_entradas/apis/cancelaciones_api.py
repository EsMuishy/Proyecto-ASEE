# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c5_entradas.apis.cancelaciones_api_base import BaseCancelacionesApi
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
from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c5_entradas.models.error import Error
from c5_entradas.models.request_cancellation_request import RequestCancellationRequest
from c5_entradas.models.resolution import Resolution
from c5_entradas.models.ticket import Ticket
from c5_entradas.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c5_entradas.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/cancellations",
    responses={
        200: {"model": List[Ticket], "description": "Entradas con cancelación solicitada."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Cancelaciones"],
    summary="Cancelaciones pendientes",
    response_model_by_alias=True,
)
async def list_pending_cancellations(
    event_id: Annotated[Optional[StrictStr], Field(description="Evento.")] = Query(None, description="Evento.", alias="event_id"),
    limit: Annotated[Optional[Annotated[int, Field(le=100, ge=1)]], Field(description="Número máximo de resultados.")] = Query(50, description="Número máximo de resultados.", alias="limit", ge=1, le=100),
    offset: Annotated[Optional[Annotated[int, Field(ge=0)]], Field(description="Número de resultados a saltar (paginación).")] = Query(0, description="Número de resultados a saltar (paginación).", alias="offset", ge=0),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Ticket]:
    """Devuelve las entradas con la cancelación solicitada y pendiente de resolver. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseCancelacionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseCancelacionesApi.subclasses[0]().list_pending_cancellations(event_id, limit, offset)


@router.post(
    "/tickets/{ticket_id}/cancellation",
    responses={
        200: {"model": Ticket, "description": "Cancelación solicitada."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "La entrada no está activa o el evento ya ha empezado (RN-C5-03)."},
    },
    tags=["Cancelaciones"],
    summary="Solicitar la cancelación",
    response_model_by_alias=True,
)
async def request_cancellation(
    ticket_id: Annotated[StrictStr, Field(description="Identificador de la entrada.")] = Path(..., description="Identificador de la entrada."),
    request_cancellation_request: Optional[RequestCancellationRequest] = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Ticket:
    """Solo el propietario, solo si la entrada está &#x60;active&#x60; y solo antes de la fecha de inicio del evento (RN-C5-03), que se compara con la copia &#x60;event_date&#x60; guardada en la entrada al comprarla, sin consultar a C2. Publica EV-11 (outbox). No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
    if not BaseCancelacionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseCancelacionesApi.subclasses[0]().request_cancellation(ticket_id, request_cancellation_request)


@router.post(
    "/tickets/{ticket_id}/cancellation/resolution",
    responses={
        200: {"model": Ticket, "description": "Cancelación resuelta."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "La entrada no tiene una cancelación pendiente."},
    },
    tags=["Cancelaciones"],
    summary="Resolver una cancelación",
    response_model_by_alias=True,
)
async def resolve_cancellation(
    ticket_id: Annotated[StrictStr, Field(description="Identificador de la entrada.")] = Path(..., description="Identificador de la entrada."),
    resolution: Resolution = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Ticket:
    """Solo entradas en &#x60;cancellation_requested&#x60;. Aprobar: la entrada pasa a &#x60;cancelled&#x60; y el &#x60;sold&#x60; del fragmento en el que se contó la venta (&#x60;shard_id&#x60;) se decrementa en la misma transacción, junto con EV-12 en el outbox. Rechazar: vuelve a &#x60;active&#x60; (RN-C5-04). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseCancelacionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseCancelacionesApi.subclasses[0]().resolve_cancellation(ticket_id, resolution)
