# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from datetime import date
from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c2_escaleta.models.error import Error
from c2_escaleta.models.lineup import Lineup
from c2_escaleta.models.slot import Slot
from c2_escaleta.models.slot_create import SlotCreate
from c2_escaleta.models.slot_update import SlotUpdate
from c2_escaleta.security_api import get_token_bearerAuth

class BaseActuacionesApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseActuacionesApi.subclasses = BaseActuacionesApi.subclasses + (cls,)
    async def create_slot(
        self,
        event_id: Annotated[StrictStr, Field(description="Identificador del evento.")],
        slot_create: SlotCreate,
    ) -> Slot:
        """Valida que el evento está en &#x60;draft&#x60; o &#x60;published&#x60; (nunca &#x60;finished&#x60;, RN-C2-04, ADR-16), que el escenario es de tipo escenario y pertenece al evento (RN-C2-04), que el artista está activo (RN-C3-03), las fechas del evento (RN-C2-03) y la ausencia de solapes (RN-C2-01, RN-C2-02). Los escenarios de un borrador ya existen en C4 porque su réplica &#x60;event_refs&#x60; se alimenta de EV-17 (ADR-16). Guarda una copia del nombre del artista que devuelve I-06 (&#x60;artist_name&#x60;). Nace &#x60;scheduled&#x60; con &#x60;version: 1&#x60; y escribe EV-04 en el outbox en la misma transacción (RN-C2-08, RN-C2-09). C8 la invoca en la interacción I-14.  **Comunicación síncrona de tipo consulta** con otros componentes, antes de guardar la actuación:  - C2 → C4 · &#x60;GET /events/{event_id}/stages&#x60; (I-05): comprueba que el escenario existe, es de tipo escenario y pertenece al evento. - C2 → C3 · &#x60;GET /artists/{artist_id}/validation&#x60; (I-06): comprueba que el artista existe y está activo, y obtiene su nombre.  Si C4 o C3 no responden se devuelve 503 y no se guarda nada.  **Roles permitidos:** admin."""
        ...


    async def get_lineup(
        self,
        event_id: Annotated[StrictStr, Field(description="Identificador del evento.")],
    ) -> Lineup:
        """Actuaciones agrupadas por día y escenario, lista para pintarse en el front-end. **Autenticación opcional:** si el evento no está &#x60;published&#x60; o &#x60;finished&#x60; solo lo ve el rol &#x60;admin&#x60;; para el resto responde 404, igual que &#x60;GET /events/{event_id}&#x60; (RN-C2-05), porque desde la v1.2 se pueden programar actuaciones en borrador. No requiere comunicación con otros componentes."""
        ...


    async def get_slot(
        self,
        slot_id: Annotated[StrictStr, Field(description="Identificador de la actuación.")],
    ) -> Slot:
        """Devuelve una actuación a partir de su identificador. **Autenticación opcional:** si el evento no está &#x60;published&#x60; o &#x60;finished&#x60; solo lo ve el rol &#x60;admin&#x60;; para el resto responde 404, igual que &#x60;GET /events/{event_id}&#x60; (RN-C2-05), porque desde la v1.2 se pueden programar actuaciones en borrador. No requiere comunicación con otros componentes."""
        ...


    async def list_event_slots(
        self,
        event_id: Annotated[StrictStr, Field(description="Identificador del evento.")],
        day: Annotated[Optional[date], Field(description="Día concreto.")],
        stage_id: Annotated[Optional[StrictStr], Field(description="Escenario.")],
        artist_id: Annotated[Optional[StrictStr], Field(description="Artista.")],
    ) -> List[Slot]:
        """Devuelve las actuaciones de un evento ordenadas por fecha y hora de inicio. **Autenticación opcional:** si el evento no está &#x60;published&#x60; o &#x60;finished&#x60; solo lo ve el rol &#x60;admin&#x60;; para el resto responde 404, igual que &#x60;GET /events/{event_id}&#x60; (RN-C2-05), porque desde la v1.2 se pueden programar actuaciones en borrador. No requiere comunicación con otros componentes."""
        ...


    async def update_slot(
        self,
        slot_id: Annotated[StrictStr, Field(description="Identificador de la actuación.")],
        slot_update: SlotUpdate,
    ) -> Slot:
        """Vuelve a comprobar las fechas del evento (RN-C2-03) y las reglas de solape (RN-C2-01, RN-C2-02). Si el evento ha finalizado no se admiten cambios. También confirma (&#x60;status: confirmed&#x60;) o cancela (&#x60;status: cancelled&#x60;) la actuación: no hay borrado físico (memoria 4.2). Transiciones válidas (RN-C2-08): &#x60;scheduled&#x60; → &#x60;confirmed&#x60;, &#x60;scheduled&#x60; → &#x60;cancelled&#x60; y &#x60;confirmed&#x60; → &#x60;cancelled&#x60;; &#x60;cancelled&#x60; es final. Publica EV-05 con la actuación completa, la nueva &#x60;version&#x60; y, si cambia el artista, &#x60;previous_artist_id&#x60;, para que C3 marque el slot como &#x60;moved&#x60; en el artista anterior (RN-C3-04). C8 la invoca en la interacción I-14.  **Comunicación síncrona de tipo consulta**, solo si cambia el escenario o el artista:  - C2 → C4 · &#x60;GET /events/{event_id}/stages&#x60; (I-05): valida el nuevo escenario (RN-C2-04). - C2 → C3 · &#x60;GET /artists/{artist_id}/validation&#x60; (I-06): valida el nuevo artista (RN-C3-03).  Si C4 o C3 no responden se devuelve 503 y no se modifica nada.  **Roles permitidos:** admin."""
        ...
