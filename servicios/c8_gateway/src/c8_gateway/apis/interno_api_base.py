# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from typing import Any
from c8_gateway.models.domain_event import DomainEvent
from c8_gateway.models.error import Error
from c8_gateway.security_api import get_token_brokerAuth

class BaseInternoApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseInternoApi.subclasses = BaseInternoApi.subclasses + (cls,)
    async def ingest_domain_event(
        self,
        domain_event: DomainEvent,
    ) -> None:
        """Recibe EV-02 RolCambiado de C1. Borra todas las sesiones del usuario mediante el índice &#x60;user_sessions&#x60; y registra en &#x60;role_revocations&#x60; el instante del cambio (&#x60;occurred_at&#x60;), la versión del usuario y una caducidad de una hora: hasta entonces se rechaza con 401 cualquier Bearer cuyo &#x60;iat&#x60; sea anterior (RN-C8-04, RN-C8-05). Su siguiente petición le obliga a autenticarse con el rol nuevo. Un mensaje con versión menor o igual a la guardada se descarta y se responde igualmente 204 (ADR-17).  Es una comunicación asíncrona por eventos: no hace llamadas síncronas a otros componentes.  **Uso interno:** solo accesible desde la red interna para el publicador o el broker (memoria 7.2)."""
        ...
