# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List
from typing_extensions import Annotated
from c8_gateway.models.error import Error
from c8_gateway.models.rental_detail import RentalDetail
from c8_gateway.models.resolution import Resolution
from c8_gateway.models.stats_summary import StatsSummary
from c8_gateway.models.ticket import Ticket
from c8_gateway.models.user_summary import UserSummary
from c8_gateway.security_api import get_token_cookieAuth, get_token_bearerAuth

class BaseAdministracinApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseAdministracinApi.subclasses = BaseAdministracinApi.subclasses + (cls,)
    async def admin_list_cancellations(
        self,
    ) -> List[Ticket]:
        """**Comunicación síncrona de tipo consulta:** C8 → C5 · &#x60;GET /cancellations&#x60;.  **Roles permitidos:** admin."""
        ...


    async def admin_list_rentals(
        self,
    ) -> List[RentalDetail]:
        """**Comunicación síncrona de tipo consulta:** C8 → C4 · &#x60;GET /rentals?status&#x3D;pending&#x60;.  **Roles permitidos:** admin."""
        ...


    async def admin_list_users(
        self,
    ) -> List[UserSummary]:
        """**Comunicación síncrona de tipo consulta:** C8 → C1 · &#x60;GET /users&#x60;.  **Roles permitidos:** admin."""
        ...


    async def admin_resolve_cancellation(
        self,
        ticket_id: Annotated[StrictStr, Field(description="Entrada.")],
        resolution: Resolution,
    ) -> Ticket:
        """**Comunicación síncrona de tipo comando:** C8 → C5 · &#x60;POST /tickets/{ticket_id}/cancellation/resolution&#x60;.  **Roles permitidos:** admin."""
        ...


    async def admin_resolve_rental(
        self,
        rental_id: Annotated[StrictStr, Field(description="Solicitud de alquiler (C4).")],
        resolution: Resolution,
    ) -> RentalDetail:
        """**Comunicación síncrona de tipo comando:** C8 → C4 · &#x60;POST /rentals/{rental_id}/resolution&#x60; (I-10). Se resuelve por &#x60;rental_id&#x60; porque &#x60;rentals&#x60; es la fuente de verdad del alquiler (RN-C4-05); el &#x60;user_id&#x60; del administrador viaja en el contexto de seguridad y C4 lo guarda en &#x60;resolved_by&#x60;.  **Roles permitidos:** admin."""
        ...


    async def get_stats(
        self,
    ) -> StatsSummary:
        """**Comunicación síncrona de tipo consulta:** C8 → C7 · &#x60;GET /stats/summary&#x60; (I-13).  **Roles permitidos:** admin."""
        ...
