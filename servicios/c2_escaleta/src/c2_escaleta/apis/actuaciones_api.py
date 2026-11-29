# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c2_escaleta.apis.actuaciones_api_base import BaseActuacionesApi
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
from c2_escaleta.models.lineup import Lineup
from c2_escaleta.models.slot import Slot
from c2_escaleta.models.slot_create import SlotCreate
from c2_escaleta.models.slot_update import SlotUpdate
from c2_escaleta.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c2_escaleta.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/events/{event_id}/slots",
    status_code=201,
    responses={
        201: {"model": Slot, "description": "Actuación programada."},
        400: {"model": Error, "description": "Datos no válidos: falta un campo, &#x60;end&#x60; no es posterior a &#x60;start&#x60; o el horario queda fuera de las fechas del evento (RN-C2-03)."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "La operación choca con el estado actual: solape con otra actuación del mismo escenario o artista (RN-C2-01, RN-C2-02); el evento está &#x60;finished&#x60;; según C4, el escenario no es un espacio de tipo escenario de este evento (RN-C2-04), o según C3 el artista no existe o está archivado (RN-C3-03)."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Actuaciones"],
    summary="Programar una actuación",
    response_model_by_alias=True,
)
async def create_slot(
    event_id: Annotated[StrictStr, Field(description="Identificador del evento.")] = Path(..., description="Identificador del evento."),
    slot_create: SlotCreate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Slot:
    """Valida que el evento está en &#x60;draft&#x60; o &#x60;published&#x60; (nunca &#x60;finished&#x60;, RN-C2-04, ADR-16), que el escenario es de tipo escenario y pertenece al evento (RN-C2-04), que el artista está activo (RN-C3-03), las fechas del evento (RN-C2-03) y la ausencia de solapes (RN-C2-01, RN-C2-02). Los escenarios de un borrador ya existen en C4 porque su réplica &#x60;event_refs&#x60; se alimenta de EV-17 (ADR-16). Guarda una copia del nombre del artista que devuelve I-06 (&#x60;artist_name&#x60;). Nace &#x60;scheduled&#x60; con &#x60;version: 1&#x60; y escribe EV-04 en el outbox en la misma transacción (RN-C2-08, RN-C2-09). C8 la invoca en la interacción I-14.  **Comunicación síncrona de tipo consulta** con otros componentes, antes de guardar la actuación:  - C2 → C4 · &#x60;GET /events/{event_id}/stages&#x60; (I-05): comprueba que el escenario existe, es de tipo escenario y pertenece al evento. - C2 → C3 · &#x60;GET /artists/{artist_id}/validation&#x60; (I-06): comprueba que el artista existe y está activo, y obtiene su nombre.  Si C4 o C3 no responden se devuelve 503 y no se guarda nada.  **Roles permitidos:** admin."""
    if not BaseActuacionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseActuacionesApi.subclasses[0]().create_slot(event_id, slot_create)


@router.get(
    "/events/{event_id}/lineup",
    responses={
        200: {"model": Lineup, "description": "Escaleta."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Actuaciones"],
    summary="Obtener la escaleta del evento",
    response_model_by_alias=True,
)
async def get_lineup(
    event_id: Annotated[StrictStr, Field(description="Identificador del evento.")] = Path(..., description="Identificador del evento."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Lineup:
    """Actuaciones agrupadas por día y escenario, lista para pintarse en el front-end. **Autenticación opcional:** si el evento no está &#x60;published&#x60; o &#x60;finished&#x60; solo lo ve el rol &#x60;admin&#x60;; para el resto responde 404, igual que &#x60;GET /events/{event_id}&#x60; (RN-C2-05), porque desde la v1.2 se pueden programar actuaciones en borrador. No requiere comunicación con otros componentes."""
    if not BaseActuacionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseActuacionesApi.subclasses[0]().get_lineup(event_id)


@router.get(
    "/slots/{slot_id}",
    responses={
        200: {"model": Slot, "description": "Actuación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Actuaciones"],
    summary="Obtener una actuación",
    response_model_by_alias=True,
)
async def get_slot(
    slot_id: Annotated[StrictStr, Field(description="Identificador de la actuación.")] = Path(..., description="Identificador de la actuación."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Slot:
    """Devuelve una actuación a partir de su identificador. **Autenticación opcional:** si el evento no está &#x60;published&#x60; o &#x60;finished&#x60; solo lo ve el rol &#x60;admin&#x60;; para el resto responde 404, igual que &#x60;GET /events/{event_id}&#x60; (RN-C2-05), porque desde la v1.2 se pueden programar actuaciones en borrador. No requiere comunicación con otros componentes."""
    if not BaseActuacionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseActuacionesApi.subclasses[0]().get_slot(slot_id)


@router.get(
    "/events/{event_id}/slots",
    responses={
        200: {"model": List[Slot], "description": "Actuaciones ordenadas por hora de inicio."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Actuaciones"],
    summary="Listar las actuaciones de un evento",
    response_model_by_alias=True,
)
async def list_event_slots(
    event_id: Annotated[StrictStr, Field(description="Identificador del evento.")] = Path(..., description="Identificador del evento."),
    day: Annotated[Optional[date], Field(description="Día concreto.")] = Query(None, description="Día concreto.", alias="day"),
    stage_id: Annotated[Optional[StrictStr], Field(description="Escenario.")] = Query(None, description="Escenario.", alias="stage_id"),
    artist_id: Annotated[Optional[StrictStr], Field(description="Artista.")] = Query(None, description="Artista.", alias="artist_id"),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Slot]:
    """Devuelve las actuaciones de un evento ordenadas por fecha y hora de inicio. **Autenticación opcional:** si el evento no está &#x60;published&#x60; o &#x60;finished&#x60; solo lo ve el rol &#x60;admin&#x60;; para el resto responde 404, igual que &#x60;GET /events/{event_id}&#x60; (RN-C2-05), porque desde la v1.2 se pueden programar actuaciones en borrador. No requiere comunicación con otros componentes."""
    if not BaseActuacionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseActuacionesApi.subclasses[0]().list_event_slots(event_id, day, stage_id, artist_id)


@router.patch(
    "/slots/{slot_id}",
    responses={
        200: {"model": Slot, "description": "Actuación modificada."},
        400: {"model": Error, "description": "Datos no válidos: falta un campo, &#x60;end&#x60; no es posterior a &#x60;start&#x60; o el horario queda fuera de las fechas del evento (RN-C2-03)."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "La operación choca con el estado actual: solape con otra actuación del mismo escenario o artista (RN-C2-01, RN-C2-02); el evento ha finalizado; según C4, el escenario no es un espacio de tipo escenario de este evento (RN-C2-04), o según C3 el artista no existe o está archivado (RN-C3-03); transición de estado no permitida (RN-C2-08)."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Actuaciones"],
    summary="Modificar una actuación",
    response_model_by_alias=True,
)
async def update_slot(
    slot_id: Annotated[StrictStr, Field(description="Identificador de la actuación.")] = Path(..., description="Identificador de la actuación."),
    slot_update: SlotUpdate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Slot:
    """Vuelve a comprobar las fechas del evento (RN-C2-03) y las reglas de solape (RN-C2-01, RN-C2-02). Si el evento ha finalizado no se admiten cambios. También confirma (&#x60;status: confirmed&#x60;) o cancela (&#x60;status: cancelled&#x60;) la actuación: no hay borrado físico (memoria 4.2). Transiciones válidas (RN-C2-08): &#x60;scheduled&#x60; → &#x60;confirmed&#x60;, &#x60;scheduled&#x60; → &#x60;cancelled&#x60; y &#x60;confirmed&#x60; → &#x60;cancelled&#x60;; &#x60;cancelled&#x60; es final. Publica EV-05 con la actuación completa, la nueva &#x60;version&#x60; y, si cambia el artista, &#x60;previous_artist_id&#x60;, para que C3 marque el slot como &#x60;moved&#x60; en el artista anterior (RN-C3-04). C8 la invoca en la interacción I-14.  **Comunicación síncrona de tipo consulta**, solo si cambia el escenario o el artista:  - C2 → C4 · &#x60;GET /events/{event_id}/stages&#x60; (I-05): valida el nuevo escenario (RN-C2-04). - C2 → C3 · &#x60;GET /artists/{artist_id}/validation&#x60; (I-06): valida el nuevo artista (RN-C3-03).  Si C4 o C3 no responden se devuelve 503 y no se modifica nada.  **Roles permitidos:** admin."""
    if not BaseActuacionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseActuacionesApi.subclasses[0]().update_slot(slot_id, slot_update)
