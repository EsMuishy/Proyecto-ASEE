# coding: utf-8

from fastapi import Response

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictBytes, StrictStr
from typing import List, Optional, Tuple, Union
from typing_extensions import Annotated
from c5_entradas.models.error import Error
from c5_entradas.models.ticket import Ticket
from c5_entradas.models.ticket_purchase import TicketPurchase
from c5_entradas.models.ticket_status import TicketStatus
from c5_entradas.security_api import get_token_bearerAuth

class BaseEntradasApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseEntradasApi.subclasses = BaseEntradasApi.subclasses + (cls,)
    async def buy_ticket(
        self,
        ticket_purchase: TicketPurchase,
    ) -> Ticket:
        """C8 la invoca en la interacción I-09. Solo clientes (RN-C5-01), según el rol del contexto de seguridad (ADR-11).  1. Comprueba con la réplica local &#x60;event_refs&#x60; que el evento del abono está &#x60;published&#x60; y no ha empezado (RN-C5-06). Si la réplica todavía no tiene el evento responde 409 (consistencia eventual aceptada, ADR-14). 2. Elige al azar un fragmento con plazas y, en **una transacción sobre ese fragmento**, lee su &#x60;sold&#x60;, comprueba &#x60;sold &lt; quota&#x60;, lo incrementa, crea la entrada (con &#x60;shard_id&#x60;, precio fijado según RN-C5-02 y copias &#x60;event_name&#x60; y &#x60;event_date&#x60; de &#x60;event_refs&#x60;, RN-C5-07) y escribe EV-10 en el outbox. Si el fragmento se llena entre medias prueba otro; si no queda ninguno con plazas responde 409 (RN-C5-05, ADR-18).  No requiere comunicación con otros componentes: la venta no depende de C2 ni de C7 (RNF-02, QAS-02).  **Roles permitidos:** client."""
        ...


    async def get_ticket(
        self,
        ticket_id: Annotated[StrictStr, Field(description="Identificador de la entrada.")],
    ) -> Ticket:
        """Solo el propietario o un administrador. No requiere comunicación con otros componentes.  **Roles permitidos:** client, admin."""
        ...


    async def get_ticket_qr(
        self,
        ticket_id: Annotated[StrictStr, Field(description="Identificador de la entrada.")],
    ) -> Response:
        """Devuelve el código QR de una entrada activa para el control de acceso. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
        ...


    async def list_my_tickets(
        self,
        status: Annotated[Optional[TicketStatus], Field(description="Filtra por estado.")],
    ) -> List[Ticket]:
        """Devuelve las entradas del cliente autenticado. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
        ...
