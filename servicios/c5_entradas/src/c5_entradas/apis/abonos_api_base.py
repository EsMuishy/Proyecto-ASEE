# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List
from typing_extensions import Annotated
from c5_entradas.models.error import Error
from c5_entradas.models.model_pass import ModelPass
from c5_entradas.models.pass_create import PassCreate
from c5_entradas.models.pass_update import PassUpdate
from c5_entradas.security_api import get_token_bearerAuth

class BaseAbonosApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseAbonosApi.subclasses = BaseAbonosApi.subclasses + (cls,)
    async def create_pass(
        self,
        pass_create: PassCreate,
    ) -> ModelPass:
        """Crea un abono para un evento, con su precio y su cupo, y reparte el cupo en N fragmentos (20 por defecto) con &#x60;sold: 0&#x60; (ADR-18). Se admiten eventos &#x60;draft&#x60; o &#x60;published&#x60; según la réplica &#x60;event_refs&#x60;, para preparar la venta antes de publicar el evento (ADR-16); nunca &#x60;finished&#x60;. Publica EV-19 AbonoActualizado para que C7 conozca el cupo total del evento. No requiere comunicación con otros componentes (I-07 retirada, ADR-14).  **Roles permitidos:** admin."""
        ...


    async def get_pass(
        self,
        pass_id: Annotated[StrictStr, Field(description="Identificador del abono.")],
    ) -> ModelPass:
        """Devuelve un abono a partir de su identificador. No requiere comunicación con otros componentes."""
        ...


    async def list_event_passes(
        self,
        event_id: Annotated[StrictStr, Field(description="Evento (C2).")],
    ) -> List[ModelPass]:
        """Devuelve los abonos de un evento con las entradas que quedan de cada uno (suma de &#x60;quota − sold&#x60; de sus fragmentos). **Autenticación opcional:** sin contexto o con rol &#x60;client&#x60; o &#x60;provider&#x60; solo se devuelven abonos de eventos &#x60;published&#x60; o &#x60;finished&#x60; según &#x60;event_refs&#x60; (RN-C2-05); el rol &#x60;admin&#x60; ve también los que prepara en borrador. Si el evento no existe, no es visible o no tiene abonos devuelve una lista vacía, por eso no hay 404: los eventos pertenecen a C2. Si se envía un contexto de seguridad no válido responde 401 en lugar de tratar la petición como anónima. No requiere comunicación con otros componentes."""
        ...


    async def update_pass(
        self,
        pass_id: Annotated[StrictStr, Field(description="Identificador del abono.")],
        pass_update: PassUpdate,
    ) -> ModelPass:
        """Cambiar el precio no afecta a las entradas ya vendidas (RN-C5-02). Si cambia &#x60;quota&#x60;, el nuevo cupo se reparte entre los fragmentos sin dejar ninguno con un sub-cupo menor que su &#x60;sold&#x60;, en una transacción. Para dejar de vender un abono basta con fijar &#x60;quota&#x60; igual a las entradas vendidas. Publica EV-19 AbonoActualizado. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...
