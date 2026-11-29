# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from typing import Any
from c5_entradas.models.domain_event import DomainEvent
from c5_entradas.models.error import Error
from c5_entradas.security_api import get_token_bearerAuth

class BaseInternoApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseInternoApi.subclasses = BaseInternoApi.subclasses + (cls,)
    async def ingest_domain_event(
        self,
        domain_event: DomainEvent,
    ) -> None:
        """Recibe EV-17 EventoCreado, EV-03 EventoPublicado y EV-15 EventoModificado de C2 y mantiene la réplica &#x60;event_refs&#x60; (ADR-14), con la misma estructura que la de C4. EV-17 da de alta el borrador para poder preparar abonos (ADR-16). Un cambio solo se aplica si su &#x60;aggregate_version&#x60; es mayor que la versión guardada; si no, se descarta y se responde igualmente 204 (ADR-17). Un cambio posterior de la fecha del evento **no** modifica la copia &#x60;event_date&#x60; de las entradas ya vendidas, que es histórica (memoria 5.4).  El sobre es el común de la memoria (6.4) y &#x60;type&#x60; determina el esquema de &#x60;data&#x60; (discriminador). Es una comunicación asíncrona por eventos: no hace llamadas síncronas a otros componentes.  **Uso interno:** solo acepta mensajes del publicador o del broker (memoria 7.2); no expuesto al cliente final a través del gateway."""
        ...
