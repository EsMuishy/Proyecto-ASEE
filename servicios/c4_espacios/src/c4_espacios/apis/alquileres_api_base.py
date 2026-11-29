# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c4_espacios.models.error import Error
from c4_espacios.models.rental import Rental
from c4_espacios.models.rental_detail import RentalDetail
from c4_espacios.models.rental_status import RentalStatus
from c4_espacios.models.request_rental_request import RequestRentalRequest
from c4_espacios.models.resolution import Resolution
from c4_espacios.security_api import get_token_bearerAuth

class BaseAlquileresApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseAlquileresApi.subclasses = BaseAlquileresApi.subclasses + (cls,)
    async def get_rental(
        self,
        rental_id: Annotated[StrictStr, Field(description="Identificador de la solicitud.")],
    ) -> RentalDetail:
        """Accesible para el proveedor que la hizo y para el administrador. No requiere comunicación con otros componentes.  **Roles permitidos:** provider, admin."""
        ...


    async def list_my_rentals(
        self,
    ) -> List[RentalDetail]:
        """Devuelve las solicitudes y los alquileres del proveedor autenticado. No requiere comunicación con otros componentes.  **Roles permitidos:** provider."""
        ...


    async def list_rentals(
        self,
        status: Annotated[Optional[RentalStatus], Field(description="Estado de la solicitud.")],
        event_id: Annotated[Optional[StrictStr], Field(description="Evento.")],
        limit: Annotated[Optional[Annotated[int, Field(le=100, strict=True, ge=1)]], Field(description="Número máximo de resultados.")],
        offset: Annotated[Optional[Annotated[int, Field(strict=True, ge=0)]], Field(description="Número de resultados a saltar (paginación).")],
    ) -> List[RentalDetail]:
        """Devuelve las solicitudes de alquiler, con la opción de filtrar por estado (p. ej. las pendientes de resolver). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def request_rental(
        self,
        space_id: Annotated[StrictStr, Field(description="Identificador del espacio.")],
        request_rental_request: Optional[RequestRentalRequest],
    ) -> Rental:
        """Solo proveedores (RN-C4-02) y solo espacios &#x60;free&#x60; (RN-C4-01) de eventos &#x60;published&#x60; según &#x60;event_refs&#x60; (RN-C4-06): en borrador o finalizados no se admiten solicitudes. Los escenarios no se alquilan (RN-C4-03). Crea el &#x60;Rental&#x60; en estado &#x60;pending&#x60;, con el mensaje opcional del proveedor en &#x60;provider_comment&#x60;, y pasa el espacio a &#x60;requested&#x60; en la misma transacción (RN-C4-05). Publica EV-07. Si dos proveedores solicitan a la vez el mismo espacio, la transacción de uno de ellos falla con 409 (RN-C4-05).  El rol del solicitante se toma del contexto de seguridad que envía C8 (ADR-11), así que no requiere comunicación con otros componentes. C8 la invoca en la interacción I-10.  **Roles permitidos:** provider."""
        ...


    async def resolve_rental(
        self,
        rental_id: Annotated[StrictStr, Field(description="Identificador de la solicitud.")],
        resolution: Resolution,
    ) -> RentalDetail:
        """Aprobar: espacio &#x60;rented&#x60; y EV-08. Rechazar: espacio &#x60;free&#x60;, &#x60;rented_by&#x60; vacío (RN-C4-04) y EV-09. El &#x60;Rental&#x60; (con &#x60;resolved_at&#x60; y &#x60;resolved_by&#x60; tomado del contexto de seguridad), la proyección del espacio y el evento del outbox se escriben en la misma transacción (RN-C4-05). No se resuelven solicitudes de eventos &#x60;finished&#x60;. C8 la invoca en la interacción I-10. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...
