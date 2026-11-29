# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictBool, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c2_escaleta.models.error import Error
from c2_escaleta.models.slot import Slot
from c2_escaleta.security_api import get_token_bearerAuth

class BaseInternoApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseInternoApi.subclasses = BaseInternoApi.subclasses + (cls,)
    async def list_artist_slots(
        self,
        artist_id: Annotated[StrictStr, Field(description="Identificador del artista (C3).")],
        only_active: Annotated[Optional[StrictBool], Field(description="Excluir actuaciones canceladas.")],
    ) -> List[Slot]:
        """Interacción I-12 (C7 → C2): C7 la usa para recomendar artistas que comparten evento (RN-C7-04). C3 no la necesita: decide si puede archivar un artista con su réplica &#x60;artist_slots&#x60; (RN-C3-02). Si el artista no tiene actuaciones devuelve una lista vacía, por eso no hay 404: los artistas pertenecen a C3. No requiere comunicación con otros componentes.  **Uso interno:** llamada entre componentes, no expuesta al cliente final a través del gateway."""
        ...
