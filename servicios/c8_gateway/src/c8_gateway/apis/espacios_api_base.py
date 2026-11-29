# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List, Optional, Union
from typing_extensions import Annotated
from c8_gateway.models.error import Error
from c8_gateway.models.rental import Rental
from c8_gateway.models.request_rental_request import RequestRentalRequest
from c8_gateway.models.space import Space
from c8_gateway.models.space_type import SpaceType
from c8_gateway.security_api import get_token_cookieAuth, get_token_bearerAuth

class BaseEspaciosApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseEspaciosApi.subclasses = BaseEspaciosApi.subclasses + (cls,)
    async def get_space(
        self,
        space_id: Annotated[StrictStr, Field(description="Espacio.")],
    ) -> Space:
        """**Comunicación síncrona de tipo consulta:** C8 → C4 · &#x60;GET /spaces/{space_id}&#x60;."""
        ...


    async def list_spaces(
        self,
        space_type: Annotated[Optional[SpaceType], Field(description="Tipo de espacio.")],
        max_size: Annotated[Optional[Union[Annotated[float, Field(strict=True, ge=0)], Annotated[int, Field(strict=True, ge=0)]]], Field(description="Superficie máxima (m²).")],
        location: Annotated[Optional[StrictStr], Field(description="Subcadena de la ubicación.")],
        max_price: Annotated[Optional[Union[Annotated[float, Field(strict=True, ge=0)], Annotated[int, Field(strict=True, ge=0)]]], Field(description="Precio máximo (€).")],
    ) -> List[Space]:
        """**Comunicación síncrona de tipo consulta:** C8 → C4 · &#x60;GET /spaces&#x60;."""
        ...


    async def request_rental(
        self,
        space_id: Annotated[StrictStr, Field(description="Espacio.")],
        request_rental_request: Optional[RequestRentalRequest],
    ) -> Rental:
        """**Comunicación síncrona de tipo comando:** C8 → C4 · &#x60;POST /spaces/{space_id}/rentals&#x60; (I-10). El mensaje opcional del proveedor se reenvía a C4, que lo guarda en &#x60;provider_comment&#x60;.  **Roles permitidos:** provider."""
        ...
