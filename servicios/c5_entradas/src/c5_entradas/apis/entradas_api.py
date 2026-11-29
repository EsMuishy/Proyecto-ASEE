# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c5_entradas.apis.entradas_api_base import BaseEntradasApi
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
from pydantic import Field, StrictBytes, StrictStr
from typing import List, Optional, Tuple, Union
from typing_extensions import Annotated
from c5_entradas.models.error import Error
from c5_entradas.models.ticket import Ticket
from c5_entradas.models.ticket_purchase import TicketPurchase
from c5_entradas.models.ticket_status import TicketStatus
from c5_entradas.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c5_entradas.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/tickets",
    status_code=201,
    responses={
        201: {"model": Ticket, "description": "Entrada comprada."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El abono no existe."},
        409: {"model": Error, "description": "Abono agotado (RN-C5-05), el evento no está publicado o ya ha empezado (RN-C5-06), o el evento todavía no está en la réplica &#x60;event_refs&#x60; (ADR-14)."},
    },
    tags=["Entradas"],
    summary="Comprar una entrada",
    response_model_by_alias=True,
)
async def buy_ticket(
    ticket_purchase: TicketPurchase = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Ticket:
    """C8 la invoca en la interacción I-09. Solo clientes (RN-C5-01), según el rol del contexto de seguridad (ADR-11).  1. Comprueba con la réplica local &#x60;event_refs&#x60; que el evento del abono está &#x60;published&#x60; y no ha empezado (RN-C5-06). Si la réplica todavía no tiene el evento responde 409 (consistencia eventual aceptada, ADR-14). 2. Elige al azar un fragmento con plazas y, en **una transacción sobre ese fragmento**, lee su &#x60;sold&#x60;, comprueba &#x60;sold &lt; quota&#x60;, lo incrementa, crea la entrada (con &#x60;shard_id&#x60;, precio fijado según RN-C5-02 y copias &#x60;event_name&#x60; y &#x60;event_date&#x60; de &#x60;event_refs&#x60;, RN-C5-07) y escribe EV-10 en el outbox. Si el fragmento se llena entre medias prueba otro; si no queda ninguno con plazas responde 409 (RN-C5-05, ADR-18).  No requiere comunicación con otros componentes: la venta no depende de C2 ni de C7 (RNF-02, QAS-02).  **Roles permitidos:** client."""
    if not BaseEntradasApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEntradasApi.subclasses[0]().buy_ticket(ticket_purchase)


@router.get(
    "/tickets/{ticket_id}",
    responses={
        200: {"model": Ticket, "description": "Entrada."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Entradas"],
    summary="Obtener una entrada",
    response_model_by_alias=True,
)
async def get_ticket(
    ticket_id: Annotated[StrictStr, Field(description="Identificador de la entrada.")] = Path(..., description="Identificador de la entrada."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Ticket:
    """Solo el propietario o un administrador. No requiere comunicación con otros componentes.  **Roles permitidos:** client, admin."""
    if not BaseEntradasApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEntradasApi.subclasses[0]().get_ticket(ticket_id)


@router.get(
    "/tickets/{ticket_id}/qr",
    responses={
        200: {"description": "Imagen PNG del código QR."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        409: {"model": Error, "description": "La entrada está cancelada."},
    },
    tags=["Entradas"],
    summary="Código QR de la entrada",
    response_model_by_alias=True,
)
async def get_ticket_qr(
    ticket_id: Annotated[StrictStr, Field(description="Identificador de la entrada.")] = Path(..., description="Identificador de la entrada."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> Response:
    """Devuelve el código QR de una entrada activa para el control de acceso. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
    if not BaseEntradasApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEntradasApi.subclasses[0]().get_ticket_qr(ticket_id)


@router.get(
    "/tickets/me",
    responses={
        200: {"model": List[Ticket], "description": "Entradas del usuario autenticado."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Entradas"],
    summary="Mis entradas",
    response_model_by_alias=True,
)
async def list_my_tickets(
    status: Annotated[Optional[TicketStatus], Field(description="Filtra por estado.")] = Query(None, description="Filtra por estado.", alias="status"),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Ticket]:
    """Devuelve las entradas del cliente autenticado. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
    if not BaseEntradasApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEntradasApi.subclasses[0]().list_my_tickets(status)
