# coding: utf-8

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c2_escaleta.apis.interno_api_base import BaseInternoApi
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
from pydantic import Field, StrictBool, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c2_escaleta.models.error import Error
from c2_escaleta.models.slot import Slot
from c2_escaleta.security_api import get_token_bearerAuth

router = APIRouter()

ns_pkg = c2_escaleta.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.get(
    "/artists/{artist_id}/slots",
    responses={
        200: {"model": List[Slot], "description": "Actuaciones."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
    },
    tags=["Interno"],
    summary="Actuaciones de un artista",
    response_model_by_alias=True,
)
async def list_artist_slots(
    artist_id: Annotated[StrictStr, Field(description="Identificador del artista (C3).")] = Path(..., description="Identificador del artista (C3)."),
    only_active: Annotated[Optional[StrictBool], Field(description="Excluir actuaciones canceladas.")] = Query(True, description="Excluir actuaciones canceladas.", alias="only_active"),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[Slot]:
    """Interacción I-12 (C7 → C2): C7 la usa para recomendar artistas que comparten evento (RN-C7-04). C3 no la necesita: decide si puede archivar un artista con su réplica &#x60;artist_slots&#x60; (RN-C3-02). Si el artista no tiene actuaciones devuelve una lista vacía, por eso no hay 404: los artistas pertenecen a C3. No requiere comunicación con otros componentes.  **Uso interno:** llamada entre componentes, no expuesta al cliente final a través del gateway."""
    if not BaseInternoApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BaseInternoApi.subclasses[0]().list_artist_slots(artist_id, only_active)
