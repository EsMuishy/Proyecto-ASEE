# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c7_analitica.apis.recomendaciones_api_base import BaseRecomendacionesApi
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
from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c7_analitica.models.artist_recommendation import ArtistRecommendation
from c7_analitica.models.error import Error
from c7_analitica.models.personal_recommendations import PersonalRecommendations
from c7_analitica.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c7_analitica.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/recommendations/artists/{artist_id}",
    responses={
        200: {"model": List[ArtistRecommendation], "description": "Recomendaciones ordenadas por relevancia."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
        503: {"model": Error, "description": "Un componente del que depende esta operación no está disponible; no se ha hecho ningún cambio."},
    },
    tags=["Recomendaciones"],
    summary="Artistas similares",
    response_model_by_alias=True,
)
async def recommend_artists(
    artist_id: Annotated[StrictStr, Field(description="Artista de referencia (C3).")] = Path(..., description="Artista de referencia (C3)."),
    limit: Annotated[Optional[Annotated[int, Field(le=20, ge=1)]], Field(description="Máximo de recomendaciones.")] = Query(4, description="Máximo de recomendaciones.", alias="limit", ge=1, le=20),
) -> List[ArtistRecommendation]:
    """Primero artistas del mismo género y, si faltan, los que comparten evento (RN-C7-04). C8 la invoca en la interacción I-13.  **Comunicación síncrona de tipo consulta** con otros componentes (I-12):  - C7 → C3 · &#x60;GET /artists/{artist_id}&#x60;: género del artista (404 si no existe) y, con &#x60;GET /artists?genre&#x3D;…&#x60;, los artistas activos del mismo género. - C7 → C2 · &#x60;GET /artists/{artist_id}/slots&#x60;: actuaciones del artista, para encontrar los que comparten evento con él. - C7 → C3 · &#x60;GET /artists?ids&#x3D;…&#x60;: nombre e imagen de los recomendados, en una sola llamada.  Si C3 no responde se devuelve 503. Si solo falla C2 se devuelven las recomendaciones por género, sin las de evento compartido (degradación parcial)."""
    if not BaseRecomendacionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseRecomendacionesApi.subclasses[0]().recommend_artists(artist_id, limit)


@router.get(
    "/recommendations/me",
    responses={
        200: {"model": PersonalRecommendations, "description": "Recomendaciones."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Recomendaciones"],
    summary="Recomendaciones personalizadas",
    response_model_by_alias=True,
)
async def recommend_for_me(
    limit: Annotated[Optional[Annotated[int, Field(le=20, ge=1)]], Field(description="Máximo por tipo.")] = Query(5, description="Máximo por tipo.", alias="limit", ge=1, le=20),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> PersonalRecommendations:
    """Basadas en la afinidad por género calculada a partir de las compras del usuario (&#x60;user_affinity&#x60;). Solo se personalizan si el usuario dio su consentimiento (&#x60;recommendations_opt_in&#x60; en C1); sin consentimiento se devuelven recomendaciones genéricas (RN-C7-05). C8 la invoca en la interacción I-13. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
    if not BaseRecomendacionesApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseRecomendacionesApi.subclasses[0]().recommend_for_me(limit)
