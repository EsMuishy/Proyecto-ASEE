# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from datetime import date
from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c8_gateway.models.error import Error
from c8_gateway.models.event import Event
from c8_gateway.models.event_detail import EventDetail


class BaseProgramacinApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseProgramacinApi.subclasses = BaseProgramacinApi.subclasses + (cls,)
    async def get_event_detail(
        self,
        event_id: Annotated[StrictStr, Field(description="Evento.")],
    ) -> EventDetail:
        """Respuesta compuesta por el gateway a partir de tres componentes (interacción I-04).  **Comunicación síncrona de tipo consulta** con tres componentes:  - C8 → C2 · &#x60;GET /events/{event_id}&#x60;: datos del evento. - C8 → C3 · &#x60;GET /artists?ids&#x3D;…&#x60;: datos de los artistas del cartel, en una sola llamada. - C8 → C5 · &#x60;GET /events/{event_id}/passes&#x60;: abonos a la venta."""
        ...


    async def list_events(
        self,
        name: Annotated[Optional[StrictStr], Field(description="Subcadena del nombre.")],
        date_from: Annotated[Optional[date], Field(description="Fecha mínima.")],
        date_to: Annotated[Optional[date], Field(description="Fecha máxima.")],
    ) -> List[Event]:
        """**Comunicación síncrona de tipo consulta:** C8 → C2 · &#x60;GET /events&#x60; (I-03)."""
        ...
