# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c7_analitica.apis.estadsticas_api_base import BaseEstadsticasApi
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
from pydantic import Field, StrictStr, field_validator
from typing import List, Optional
from typing_extensions import Annotated
from c7_analitica.models.error import Error
from c7_analitica.models.event_stats import EventStats
from c7_analitica.models.product_stats import ProductStats
from c7_analitica.models.stats_summary import StatsSummary
from c7_analitica.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c7_analitica.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/stats/events/{event_id}",
    responses={
        200: {"model": EventStats, "description": "Métricas del evento."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Estadísticas"],
    summary="Métricas de un evento",
    response_model_by_alias=True,
)
async def get_event_stats(
    event_id: Annotated[StrictStr, Field(description="Evento (C2).")] = Path(..., description="Evento (C2)."),
    granularity: Annotated[Optional[StrictStr], Field(description="Agrupación de la serie temporal de ventas.")] = Query("day", description="Agrupación de la serie temporal de ventas.", alias="granularity"),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> EventStats:
    """Devuelve las métricas de venta y ocupación de un evento. Se calculan a partir de los eventos de dominio recibidos, sin consultar a otros componentes. No requiere comunicación con otros componentes.  **Roles permitidos:** admin (matriz de permisos de la memoria, sección 7.3). C8 la invoca en la interacción I-13."""
    if not BaseEstadsticasApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEstadsticasApi.subclasses[0]().get_event_stats(event_id, granularity)


@router.get(
    "/stats/merch",
    responses={
        200: {"model": List[ProductStats], "description": "Ventas por producto."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Estadísticas"],
    summary="Ventas por producto",
    response_model_by_alias=True,
)
async def get_merch_stats(
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[ProductStats]:
    """Devuelve las unidades vendidas y los ingresos de cada producto. Se calculan a partir de los eventos de dominio recibidos. No requiere comunicación con otros componentes.  **Roles permitidos:** admin (matriz de permisos de la memoria, sección 7.3). C8 la invoca en la interacción I-13."""
    if not BaseEstadsticasApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEstadsticasApi.subclasses[0]().get_merch_stats()


@router.get(
    "/stats/summary",
    responses={
        200: {"model": StatsSummary, "description": "Resumen."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Estadísticas"],
    summary="Resumen global",
    response_model_by_alias=True,
)
async def get_stats_summary(
    event_id: Annotated[Optional[StrictStr], Field(description="Limita el resumen a un evento.")] = Query(None, description="Limita el resumen a un evento.", alias="event_id"),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> StatsSummary:
    """Ingresos, entradas vendidas, ocupación de espacios, merch y usuarios por rol. Son agregados, sin datos personales (RN-C7-06). No requiere comunicación con otros componentes.  **Roles permitidos:** admin (matriz de permisos de la memoria, sección 7.3). C8 la invoca en la interacción I-13."""
    if not BaseEstadsticasApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseEstadsticasApi.subclasses[0]().get_stats_summary(event_id)
