# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c2_escaleta.apis.eventos_api_base import BaseEventosApi
import c2_escaleta.impl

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

from c2_escaleta.models.extra_models import TokenModel  # noqa: F401
from datetime import date
from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c2_escaleta.models.error import Error
from c2_escaleta.models.event import Event
from c2_escaleta.models.event_create import EventCreate
from c2_escaleta.models.event_status import EventStatus
from c2_escaleta.models.event_update import EventUpdate
from c2_escaleta.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c2_escaleta.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/events",
    status_code=201,
    responses={
        201: {"model": Event, "description": "Evento creado (estado draft). Se ha escrito EV-17 en el outbox."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Eventos"],
    summary="Crear un evento",
    response_model_by_alias=True,
)
async def create_event(
    event_create: EventCreate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Event:
    """Crea una nueva edición del festival. Se crea en estado &#x60;draft&#x60; y no es visible para visitantes ni clientes hasta que se publica (RN-C2-05). Publica EV-17 EventoCreado en la misma transacción (outbox, ADR-13) para que C4 y C5 añadan el borrador a su réplica &#x60;event_refs&#x60; y se puedan preparar espacios, escenarios y abonos (ADR-16). C8 la invoca en la interacción I-14. No requiere comunicación síncrona con otros componentes.  **Roles permitidos:** admin."""
    if not BaseEventosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEventosApi.subclasses[0]().create_event(event_create)


@router.get(
    "/events/{event_id}",
    responses={
        200: {"model": Event, "description": "Evento."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Eventos"],
    summary="Obtener un evento",
    response_model_by_alias=True,
)
async def get_event(
    event_id: Annotated[StrictStr, Field(description="Identificador del evento.")] = Path(..., description="Identificador del evento."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Event:
    """Devuelve el detalle de un evento. C8 lo usa para componer la página del evento junto con C3 y C5 (I-04). **Autenticación opcional:** un evento que no está &#x60;published&#x60; solo lo ve el rol &#x60;admin&#x60;; para el resto responde 404 (RN-C2-05). No requiere comunicación con otros componentes."""
    if not BaseEventosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEventosApi.subclasses[0]().get_event(event_id)


@router.get(
    "/events",
    responses={
        200: {"model": List[Event], "description": "Eventos."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
    },
    tags=["Eventos"],
    summary="Listar y buscar eventos",
    response_model_by_alias=True,
)
async def list_events(
    name: Annotated[Optional[StrictStr], Field(description="Subcadena del nombre (sin distinguir mayúsculas).")] = Query(None, description="Subcadena del nombre (sin distinguir mayúsculas).", alias="name"),
    date_from: Annotated[Optional[date], Field(description="Fecha mínima (incluida).")] = Query(None, description="Fecha mínima (incluida).", alias="date_from"),
    date_to: Annotated[Optional[date], Field(description="Fecha máxima (incluida).")] = Query(None, description="Fecha máxima (incluida).", alias="date_to"),
    status: Annotated[Optional[EventStatus], Field(description="Solo administrador.")] = Query(None, description="Solo administrador.", alias="status"),
    limit: Annotated[Optional[Annotated[int, Field(le=100, ge=1)]], Field(description="Número máximo de resultados.")] = Query(50, description="Número máximo de resultados.", alias="limit", ge=1, le=100),
    offset: Annotated[Optional[Annotated[int, Field(ge=0)]], Field(description="Número de resultados a saltar (paginación).")] = Query(0, description="Número de resultados a saltar (paginación).", alias="offset", ge=0),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Event]:
    """Ordenados por fecha. **Autenticación opcional:** sin contexto de seguridad (visitantes) o con rol &#x60;client&#x60; o &#x60;provider&#x60; solo se devuelven eventos &#x60;published&#x60; y el filtro &#x60;status&#x60; se ignora (RN-C2-05); con rol &#x60;admin&#x60; el filtro &#x60;status&#x60; admite cualquier estado. No requiere comunicación con otros componentes."""
    if not BaseEventosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEventosApi.subclasses[0]().list_events(name, date_from, date_to, status, limit, offset)


@router.patch(
    "/events/{event_id}",
    responses={
        200: {"model": Event, "description": "Evento actualizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "Transición de estado no permitida (RN-C2-07) o el evento ya ha finalizado y es de solo lectura."},
    },
    tags=["Eventos"],
    summary="Modificar un evento",
    response_model_by_alias=True,
)
async def update_event(
    event_id: Annotated[StrictStr, Field(description="Identificador del evento.")] = Path(..., description="Identificador del evento."),
    event_update: EventUpdate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Event:
    """Pasar &#x60;status&#x60; de &#x60;draft&#x60; a &#x60;published&#x60; publica EV-03 EventoPublicado. Cualquier otro cambio de nombre, fechas, lugar o estado publica EV-15 EventoModificado, **también si el evento está en borrador**, porque las réplicas &#x60;event_refs&#x60; de C4 y C5 ya lo conocen desde EV-17 (RN-C2-06, ADR-16). El evento se guarda con &#x60;version + 1&#x60; y el evento de dominio va al outbox en la misma transacción (RN-C2-09). C8 la invoca en la interacción I-14. No requiere comunicación síncrona con otros componentes.  **Roles permitidos:** admin."""
    if not BaseEventosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEventosApi.subclasses[0]().update_event(event_id, event_update)
