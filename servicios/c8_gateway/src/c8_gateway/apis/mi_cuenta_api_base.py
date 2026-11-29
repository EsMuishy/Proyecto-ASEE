# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from typing import List
from c8_gateway.models.error import Error
from c8_gateway.models.order import Order
from c8_gateway.models.rental_detail import RentalDetail
from c8_gateway.models.ticket import Ticket
from c8_gateway.models.user import User
from c8_gateway.models.user_update import UserUpdate
from c8_gateway.security_api import get_token_cookieAuth, get_token_bearerAuth

class BaseMiCuentaApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseMiCuentaApi.subclasses = BaseMiCuentaApi.subclasses + (cls,)
    async def get_me(
        self,
    ) -> User:
        """**Comunicación síncrona de tipo consulta:** C8 → C1 · &#x60;GET /users/me&#x60; (I-02).  **Roles permitidos:** client, provider, admin."""
        ...


    async def get_my_orders(
        self,
    ) -> List[Order]:
        """**Comunicación síncrona de tipo consulta:** C8 → C6 · &#x60;GET /orders/me&#x60;.  **Roles permitidos:** client."""
        ...


    async def get_my_rentals(
        self,
    ) -> List[RentalDetail]:
        """**Comunicación síncrona de tipo consulta:** C8 → C4 · &#x60;GET /rentals/me&#x60;.  **Roles permitidos:** provider."""
        ...


    async def get_my_tickets(
        self,
    ) -> List[Ticket]:
        """**Comunicación síncrona de tipo consulta:** C8 → C5 · &#x60;GET /tickets/me&#x60;.  **Roles permitidos:** client."""
        ...


    async def update_me(
        self,
        user_update: UserUpdate,
    ) -> User:
        """**Comunicación síncrona de tipo comando:** C8 → C1 · &#x60;PATCH /users/me&#x60; (I-02).  **Roles permitidos:** client, provider, admin."""
        ...
