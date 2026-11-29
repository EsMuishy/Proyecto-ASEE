# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import Any
from typing_extensions import Annotated
from c3_catalogo.models.artist_validation import ArtistValidation
from c3_catalogo.models.domain_event import DomainEvent
from c3_catalogo.models.error import Error
from c3_catalogo.security_api import get_token_bearerAuth

class BaseInternoApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseInternoApi.subclasses = BaseInternoApi.subclasses + (cls,)
    async def ingest_domain_event(
        self,
        domain_event: DomainEvent,
    ) -> None:
        """Recibe EV-04 SlotProgramado y EV-05 SlotModificado de C2 y mantiene la réplica &#x60;artist_slots&#x60; (ADR-10), con una entrada por actuación &#x60;slot_id → {status, version}&#x60;:  - EV-04 añade la entrada en el artista con el estado y la versión del slot. - EV-05 actualiza el estado de la entrada (&#x60;scheduled&#x60;, &#x60;confirmed&#x60; o &#x60;cancelled&#x60;). Si trae &#x60;previous_artist_id&#x60;, además marca el slot como &#x60;moved&#x60; en el artista anterior con la misma versión, de modo que un mensaje antiguo no lo reactive (RN-C3-04). - Un cambio solo se aplica si su &#x60;aggregate_version&#x60; es mayor que la versión guardada para ese slot; si no, se descarta y se responde igualmente 204 (duplicado o desordenado, ADR-17).  Con esa réplica C3 decide si puede archivar un artista sin consultar a C2 (RN-C3-02). El sobre es el común de la memoria (6.4) y &#x60;type&#x60; determina el esquema de &#x60;data&#x60; (discriminador). Es una comunicación asíncrona por eventos: no hace llamadas síncronas a otros componentes.  **Uso interno:** solo acepta mensajes del publicador o del broker (memoria 7.2); no expuesto al cliente final a través del gateway."""
        ...


    async def validate_artist(
        self,
        artist_id: Annotated[StrictStr, Field(description="Identificador del artista que se quiere validar.")],
    ) -> ArtistValidation:
        """Interacción I-06 (C2 → C3): C2 la usa al programar o modificar una actuación. Devuelve &#x60;exists: true&#x60; solo si el artista existe y está &#x60;active&#x60; (RN-C3-03); si no existe o está archivado responde 200 con &#x60;exists: false&#x60;, por eso no hay 404. No requiere comunicación con otros componentes.  **Uso interno:** llamada entre componentes, no expuesta al cliente final a través del gateway."""
        ...
