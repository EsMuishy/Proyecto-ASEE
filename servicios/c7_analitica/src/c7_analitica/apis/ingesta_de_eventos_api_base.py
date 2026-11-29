# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from typing import Any
from c7_analitica.models.domain_event import DomainEvent
from c7_analitica.models.error import Error
from c7_analitica.security_api import get_token_bearerAuth

class BaseIngestaDeEventosApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseIngestaDeEventosApi.subclasses = BaseIngestaDeEventosApi.subclasses + (cls,)
    async def ingest_domain_event(
        self,
        domain_event: DomainEvent,
    ) -> None:
        """Punto de entrada de los eventos publicados por C1–C6 (suscripción *push* del broker). El sobre es el común de la memoria (6.4) y &#x60;type&#x60; determina el esquema de &#x60;data&#x60; (discriminador). Es idempotente: si &#x60;event_uuid&#x60; ya se procesó responde 204 y no vuelve a contarlo (RN-C7-02); así el publicador, que entrega al menos una vez, puede reintentar sin duplicar métricas. Al recibir EV-16 con &#x60;recommendations_opt_in: false&#x60; borra la afinidad del usuario (RN-C7-05). Es una comunicación asíncrona por eventos: no hace llamadas síncronas a otros componentes.  **Uso interno:** solo acepta mensajes del publicador o del broker (memoria 7.2), no expuesta al cliente final a través del gateway."""
        ...
