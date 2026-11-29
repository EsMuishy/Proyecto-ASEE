# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c8_gateway.apis.programacin_api_base import BaseProgramacinApi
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
from datetime import date
from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c8_gateway.models.error import Error
from c8_gateway.models.event import Event
from c8_gateway.models.event_detail import EventDetail


router = APIRouter()

ns_pkg = c8_gateway.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/events/{event_id}",
    responses={
        200: {"model": EventDetail, "description": "Evento con su cartel y sus abonos."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Programación"],
    summary="Detalle de un evento",
    response_model_by_alias=True,
)
async def get_event_detail(
    event_id: Annotated[StrictStr, Field(description="Evento.")] = Path(..., description="Evento."),
) -> EventDetail:
    """Respuesta compuesta por el gateway a partir de tres componentes (interacción I-04).  **Comunicación síncrona de tipo consulta** con tres componentes:  - C8 → C2 · &#x60;GET /events/{event_id}&#x60;: datos del evento. - C8 → C3 · &#x60;GET /artists?ids&#x3D;…&#x60;: datos de los artistas del cartel, en una sola llamada. - C8 → C5 · &#x60;GET /events/{event_id}/passes&#x60;: abonos a la venta."""
    if not BaseProgramacinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseProgramacinApi.subclasses[0]().get_event_detail(event_id)


@router.get(
    "/events",
    responses={
        200: {"model": List[Event], "description": "Eventos ordenados por fecha."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Programación"],
    summary="Listar y buscar eventos",
    response_model_by_alias=True,
)
async def list_events(
    name: Annotated[Optional[StrictStr], Field(description="Subcadena del nombre.")] = Query(None, description="Subcadena del nombre.", alias="name"),
    date_from: Annotated[Optional[date], Field(description="Fecha mínima.")] = Query(None, description="Fecha mínima.", alias="date_from"),
    date_to: Annotated[Optional[date], Field(description="Fecha máxima.")] = Query(None, description="Fecha máxima.", alias="date_to"),
) -> List[Event]:
    """**Comunicación síncrona de tipo consulta:** C8 → C2 · &#x60;GET /events&#x60; (I-03)."""
    if not BaseProgramacinApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseProgramacinApi.subclasses[0]().list_events(name, date_from, date_to)
