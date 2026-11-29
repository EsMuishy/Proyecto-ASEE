"""POST /domain-events de C8 (tag Interno de c8-gateway.yaml): EV-02 RolCambiado."""
from ..apis.interno_api_base import BaseInternoApi
from ..dao.factory import get_factory
from .comun import ErrorApi, requerir_rol


class Interno(BaseInternoApi):

    async def ingest_domain_event(self, domain_event):
        """Solo acepta el pase del publicador (contexto firmado con rol `publicador`). Borra todas las
        sesiones del usuario y guarda la revocacion si su aggregate_version es mayor que la guardada
        (ADR-17), asi que los Bearer emitidos antes del cambio dan 401 (RN-C8-04, RN-C8-05). Responde 204
        siempre: un duplicado o un evento viejo ya estan aplicados."""
        requerir_rol("publicador")
        evento = domain_event.actual_instance
        if evento is None or evento.type != "RolCambiado":
            raise ErrorApi.datos_no_validos("Este componente solo consume RolCambiado (EV-02).")
        factoria = get_factory()
        usuario = evento.data.user_id
        factoria.getSessionDAO().delete_user_sessions(usuario)
        factoria.getRevocationDAO().save_revocation(usuario, evento.occurred_at, evento.aggregate_version)
