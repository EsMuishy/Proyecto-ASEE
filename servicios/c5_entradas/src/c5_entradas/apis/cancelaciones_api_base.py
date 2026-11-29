# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c5_entradas.models.error import Error
from c5_entradas.models.request_cancellation_request import RequestCancellationRequest
from c5_entradas.models.resolution import Resolution
from c5_entradas.models.ticket import Ticket
from c5_entradas.security_api import get_token_bearerAuth

class BaseCancelacionesApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseCancelacionesApi.subclasses = BaseCancelacionesApi.subclasses + (cls,)
    async def list_pending_cancellations(
        self,
        event_id: Annotated[Optional[StrictStr], Field(description="Evento.")],
        limit: Annotated[Optional[Annotated[int, Field(le=100, strict=True, ge=1)]], Field(description="Número máximo de resultados.")],
        offset: Annotated[Optional[Annotated[int, Field(strict=True, ge=0)]], Field(description="Número de resultados a saltar (paginación).")],
    ) -> List[Ticket]:
        """Devuelve las entradas con la cancelación solicitada y pendiente de resolver. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def request_cancellation(
        self,
        ticket_id: Annotated[StrictStr, Field(description="Identificador de la entrada.")],
        request_cancellation_request: Optional[RequestCancellationRequest],
    ) -> Ticket:
        """Solo el propietario, solo si la entrada está &#x60;active&#x60; y solo antes de la fecha de inicio del evento (RN-C5-03), que se compara con la copia &#x60;event_date&#x60; guardada en la entrada al comprarla, sin consultar a C2. Publica EV-11 (outbox). No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
        ...


    async def resolve_cancellation(
        self,
        ticket_id: Annotated[StrictStr, Field(description="Identificador de la entrada.")],
        resolution: Resolution,
    ) -> Ticket:
        """Solo entradas en &#x60;cancellation_requested&#x60;. Aprobar: la entrada pasa a &#x60;cancelled&#x60; y el &#x60;sold&#x60; del fragmento en el que se contó la venta (&#x60;shard_id&#x60;) se decrementa en la misma transacción, junto con EV-12 en el outbox. Rechazar: vuelve a &#x60;active&#x60; (RN-C5-04). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...
