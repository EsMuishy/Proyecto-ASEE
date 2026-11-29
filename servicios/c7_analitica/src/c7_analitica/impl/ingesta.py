"""Ingesta de eventos de dominio de C7 (tag Ingesta de eventos de c7-analitica.yaml)."""
from ..apis.ingesta_de_eventos_api_base import BaseIngestaDeEventosApi
from ..dao.factory import get_factory
from .comun import ErrorApi, requerir_rol
from .llamadas import ROL_PUBLICADOR
from .proyecciones import MANEJADORES, aplicar

VERSION_CONTRATO = 1       # version del contrato de los eventos que entiende esta version de C7


class Ingesta(BaseIngestaDeEventosApi):

    async def ingest_domain_event(self, domain_event):
        """POST /domain-events (EV-01 a EV-16, EV-18 y EV-19). Idempotente por event_uuid (RN-C7-02):
        un duplicado, o una version del agregado ya aplicada, responde 204 igualmente.
        Solo acepta el pase del publicador (uso interno, memoria 7.2): un usuario con sesion no puede
        inyectar eventos (por ejemplo ventas falsas) llamando directamente a C7."""
        requerir_rol(ROL_PUBLICADOR)
        evento = domain_event.actual_instance
        if evento is None or evento.type not in MANEJADORES:
            raise ErrorApi.datos_no_validos("Este componente no consume ese tipo de evento.")
        if evento.version != VERSION_CONTRATO:
            raise ErrorApi.datos_no_validos(f"Versión del contrato no soportada: {evento.version}.")
        get_factory().getIngestDAO().procesar(evento.event_uuid, evento.type, lambda vista: aplicar(evento, vista))
