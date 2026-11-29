# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List, Optional, Union
from typing_extensions import Annotated
from c4_espacios.models.error import Error
from c4_espacios.models.space import Space
from c4_espacios.models.space_create import SpaceCreate
from c4_espacios.models.space_status import SpaceStatus
from c4_espacios.models.space_type import SpaceType
from c4_espacios.models.space_update import SpaceUpdate
from c4_espacios.security_api import get_token_bearerAuth

class BaseEspaciosApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseEspaciosApi.subclasses = BaseEspaciosApi.subclasses + (cls,)
    async def create_space(
        self,
        space_create: SpaceCreate,
    ) -> Space:
        """Da de alta un espacio del recinto de un evento. Se crea en estado &#x60;free&#x60;. Se admiten eventos &#x60;draft&#x60; o &#x60;published&#x60; según la réplica &#x60;event_refs&#x60;, para preparar el recinto (y sus escenarios) antes de publicar el evento (RN-C4-06, ADR-16); nunca &#x60;finished&#x60;. Publica EV-18 EspacioActualizado para que C7 conozca los espacios alquilables del evento. No requiere comunicación síncrona con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def get_space(
        self,
        space_id: Annotated[StrictStr, Field(description="Identificador del espacio.")],
    ) -> Space:
        """Devuelve un espacio a partir de su identificador. **Autenticación opcional:** un espacio de un evento en borrador solo lo ve el rol &#x60;admin&#x60;; para el resto responde 404 (RN-C2-05). No requiere comunicación con otros componentes."""
        ...


    async def list_spaces(
        self,
        event_id: Annotated[Optional[StrictStr], Field(description="Evento.")],
        space_type: Annotated[Optional[SpaceType], Field(description="Tipo de espacio.")],
        max_size: Annotated[Optional[Union[Annotated[float, Field(strict=True, ge=0)], Annotated[int, Field(strict=True, ge=0)]]], Field(description="Superficie máxima (m²).")],
        location: Annotated[Optional[StrictStr], Field(description="Subcadena de la ubicación.")],
        max_price: Annotated[Optional[Union[Annotated[float, Field(strict=True, ge=0)], Annotated[int, Field(strict=True, ge=0)]]], Field(description="Precio máximo (€).")],
        status: Annotated[Optional[SpaceStatus], Field(description="Estado. Por defecto, todos.")],
        limit: Annotated[Optional[Annotated[int, Field(le=100, strict=True, ge=1)]], Field(description="Número máximo de resultados.")],
        offset: Annotated[Optional[Annotated[int, Field(strict=True, ge=0)]], Field(description="Número de resultados a saltar (paginación).")],
    ) -> List[Space]:
        """Devuelve los espacios del recinto, con filtros por evento, tipo, tamaño, ubicación, precio y estado. **Autenticación opcional:** sin contexto o con rol &#x60;client&#x60; o &#x60;provider&#x60; solo devuelve espacios de eventos &#x60;published&#x60; o &#x60;finished&#x60; según &#x60;event_refs&#x60;; el rol &#x60;admin&#x60; ve también los de eventos en borrador. No requiere comunicación con otros componentes."""
        ...


    async def update_space(
        self,
        space_id: Annotated[StrictStr, Field(description="Identificador del espacio.")],
        space_update: SpaceUpdate,
    ) -> Space:
        """Modifica los datos de un espacio. No se puede cambiar &#x60;space_type&#x60; de un espacio solicitado o alquilado, ni modificar espacios de eventos &#x60;finished&#x60; (RN-C4-06). Publica EV-18 EspacioActualizado. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...
