# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from datetime import date
from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c2_escaleta.models.error import Error
from c2_escaleta.models.event import Event
from c2_escaleta.models.event_create import EventCreate
from c2_escaleta.models.event_status import EventStatus
from c2_escaleta.models.event_update import EventUpdate
from c2_escaleta.security_api import get_token_bearerAuth

class BaseEventosApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseEventosApi.subclasses = BaseEventosApi.subclasses + (cls,)
    async def create_event(
        self,
        event_create: EventCreate,
    ) -> Event:
        """Crea una nueva edición del festival. Se crea en estado &#x60;draft&#x60; y no es visible para visitantes ni clientes hasta que se publica (RN-C2-05). Publica EV-17 EventoCreado en la misma transacción (outbox, ADR-13) para que C4 y C5 añadan el borrador a su réplica &#x60;event_refs&#x60; y se puedan preparar espacios, escenarios y abonos (ADR-16). C8 la invoca en la interacción I-14. No requiere comunicación síncrona con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def get_event(
        self,
        event_id: Annotated[StrictStr, Field(description="Identificador del evento.")],
    ) -> Event:
        """Devuelve el detalle de un evento. C8 lo usa para componer la página del evento junto con C3 y C5 (I-04). **Autenticación opcional:** un evento que no está &#x60;published&#x60; solo lo ve el rol &#x60;admin&#x60;; para el resto responde 404 (RN-C2-05). No requiere comunicación con otros componentes."""
        ...


    async def list_events(
        self,
        name: Annotated[Optional[StrictStr], Field(description="Subcadena del nombre (sin distinguir mayúsculas).")],
        date_from: Annotated[Optional[date], Field(description="Fecha mínima (incluida).")],
        date_to: Annotated[Optional[date], Field(description="Fecha máxima (incluida).")],
        status: Annotated[Optional[EventStatus], Field(description="Solo administrador.")],
        limit: Annotated[Optional[Annotated[int, Field(le=100, strict=True, ge=1)]], Field(description="Número máximo de resultados.")],
        offset: Annotated[Optional[Annotated[int, Field(strict=True, ge=0)]], Field(description="Número de resultados a saltar (paginación).")],
    ) -> List[Event]:
        """Ordenados por fecha. **Autenticación opcional:** sin contexto de seguridad (visitantes) o con rol &#x60;client&#x60; o &#x60;provider&#x60; solo se devuelven eventos &#x60;published&#x60; y el filtro &#x60;status&#x60; se ignora (RN-C2-05); con rol &#x60;admin&#x60; el filtro &#x60;status&#x60; admite cualquier estado. No requiere comunicación con otros componentes."""
        ...


    async def update_event(
        self,
        event_id: Annotated[StrictStr, Field(description="Identificador del evento.")],
        event_update: EventUpdate,
    ) -> Event:
        """Pasar &#x60;status&#x60; de &#x60;draft&#x60; a &#x60;published&#x60; publica EV-03 EventoPublicado. Cualquier otro cambio de nombre, fechas, lugar o estado publica EV-15 EventoModificado, **también si el evento está en borrador**, porque las réplicas &#x60;event_refs&#x60; de C4 y C5 ya lo conocen desde EV-17 (RN-C2-06, ADR-16). El evento se guarda con &#x60;version + 1&#x60; y el evento de dominio va al outbox en la misma transacción (RN-C2-09). C8 la invoca en la interacción I-14. No requiere comunicación síncrona con otros componentes.  **Roles permitidos:** admin."""
        ...
