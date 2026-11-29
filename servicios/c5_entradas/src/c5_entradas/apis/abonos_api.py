# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c5_entradas.apis.abonos_api_base import BaseAbonosApi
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
from typing import List
from typing_extensions import Annotated
from c5_entradas.models.error import Error
from c5_entradas.models.model_pass import ModelPass
from c5_entradas.models.pass_create import PassCreate
from c5_entradas.models.pass_update import PassUpdate
from c5_entradas.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c5_entradas.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/passes",
    status_code=201,
    responses={
        201: {"model": ModelPass, "description": "Abono creado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        409: {"model": Error, "description": "El evento ha finalizado, o todavía no está en la réplica &#x60;event_refs&#x60; (consistencia eventual; se puede reintentar en unos segundos)."},
    },
    tags=["Abonos"],
    summary="Crear un abono",
    response_model_by_alias=True,
)
async def create_pass(
    pass_create: PassCreate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> ModelPass:
    """Crea un abono para un evento, con su precio y su cupo, y reparte el cupo en N fragmentos (20 por defecto) con &#x60;sold: 0&#x60; (ADR-18). Se admiten eventos &#x60;draft&#x60; o &#x60;published&#x60; según la réplica &#x60;event_refs&#x60;, para preparar la venta antes de publicar el evento (ADR-16); nunca &#x60;finished&#x60;. Publica EV-19 AbonoActualizado para que C7 conozca el cupo total del evento. No requiere comunicación con otros componentes (I-07 retirada, ADR-14).  **Roles permitidos:** admin."""
    if not BaseAbonosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAbonosApi.subclasses[0]().create_pass(pass_create)


@router.get(
    "/passes/{pass_id}",
    responses={
        200: {"model": ModelPass, "description": "Abono."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Abonos"],
    summary="Obtener un abono",
    response_model_by_alias=True,
)
async def get_pass(
    pass_id: Annotated[StrictStr, Field(description="Identificador del abono.")] = Path(..., description="Identificador del abono."),
) -> ModelPass:
    """Devuelve un abono a partir de su identificador. No requiere comunicación con otros componentes."""
    if not BaseAbonosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAbonosApi.subclasses[0]().get_pass(pass_id)


@router.get(
    "/events/{event_id}/passes",
    responses={
        200: {"model": List[ModelPass], "description": "Abonos a la venta."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
    },
    tags=["Abonos"],
    summary="Abonos de un evento",
    response_model_by_alias=True,
)
async def list_event_passes(
    event_id: Annotated[StrictStr, Field(description="Evento (C2).")] = Path(..., description="Evento (C2)."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[ModelPass]:
    """Devuelve los abonos de un evento con las entradas que quedan de cada uno (suma de &#x60;quota − sold&#x60; de sus fragmentos). **Autenticación opcional:** sin contexto o con rol &#x60;client&#x60; o &#x60;provider&#x60; solo se devuelven abonos de eventos &#x60;published&#x60; o &#x60;finished&#x60; según &#x60;event_refs&#x60; (RN-C2-05); el rol &#x60;admin&#x60; ve también los que prepara en borrador. Si el evento no existe, no es visible o no tiene abonos devuelve una lista vacía, por eso no hay 404: los eventos pertenecen a C2. Si se envía un contexto de seguridad no válido responde 401 en lugar de tratar la petición como anónima. No requiere comunicación con otros componentes."""
    if not BaseAbonosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAbonosApi.subclasses[0]().list_event_passes(event_id)


@router.patch(
    "/passes/{pass_id}",
    responses={
        200: {"model": ModelPass, "description": "Abono actualizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "La nueva &#x60;quota&#x60; es menor que las entradas vendidas, o el evento ha finalizado."},
    },
    tags=["Abonos"],
    summary="Modificar un abono",
    response_model_by_alias=True,
)
async def update_pass(
    pass_id: Annotated[StrictStr, Field(description="Identificador del abono.")] = Path(..., description="Identificador del abono."),
    pass_update: PassUpdate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> ModelPass:
    """Cambiar el precio no afecta a las entradas ya vendidas (RN-C5-02). Si cambia &#x60;quota&#x60;, el nuevo cupo se reparte entre los fragmentos sin dejar ninguno con un sub-cupo menor que su &#x60;sold&#x60;, en una transacción. Para dejar de vender un abono basta con fijar &#x60;quota&#x60; igual a las entradas vendidas. Publica EV-19 AbonoActualizado. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
    if not BaseAbonosApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseAbonosApi.subclasses[0]().update_pass(pass_id, pass_update)
