# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List
from typing_extensions import Annotated
from c8_gateway.models.error import Error
from c8_gateway.models.merch_item import MerchItem
from c8_gateway.models.order import Order
from c8_gateway.models.order_create import OrderCreate
from c8_gateway.models.ticket import Ticket
from c8_gateway.models.ticket_purchase import TicketPurchase
from c8_gateway.security_api import get_token_cookieAuth, get_token_bearerAuth

class BaseTiendaApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseTiendaApi.subclasses = BaseTiendaApi.subclasses + (cls,)
    async def buy_ticket(
        self,
        ticket_purchase: TicketPurchase,
    ) -> Ticket:
        """**Comunicación síncrona de tipo comando:** C8 → C5 · &#x60;POST /tickets&#x60; (I-09).  **Roles permitidos:** client."""
        ...


    async def create_order(
        self,
        order_create: OrderCreate,
    ) -> Order:
        """**Comunicación síncrona de tipo comando:** C8 → C6 · &#x60;POST /orders&#x60; (I-11).  **Roles permitidos:** client."""
        ...


    async def list_merch(
        self,
    ) -> List[MerchItem]:
        """**Comunicación síncrona de tipo consulta:** C8 → C6 · &#x60;GET /merch&#x60;."""
        ...


    async def request_cancellation(
        self,
        ticket_id: Annotated[StrictStr, Field(description="Entrada.")],
    ) -> Ticket:
        """**Comunicación síncrona de tipo comando:** C8 → C5 · &#x60;POST /tickets/{ticket_id}/cancellation&#x60;.  **Roles permitidos:** client."""
        ...
