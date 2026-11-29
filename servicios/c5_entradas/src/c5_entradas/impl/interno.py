"""Operaciones de C5 para otros componentes (tag Interno de c5-entradas.yaml)."""
from ..apis.interno_api_base import BaseInternoApi
from ..dao.factory import get_factory
from .comun import requerir_rol
from .llamadas import ROL_PUBLICADOR


class Interno(BaseInternoApi):

    async def ingest_domain_event(self, domain_event):
        """EV-17 EventoCreado, EV-03 EventoPublicado y EV-15 EventoModificado de C2 -> event_refs.

        Igual que en C4: solo se aplica si su aggregate_version es mayor que la guardada (ADR-17);
        si no, se descarta y se responde 204. Las entradas vendidas NO cambian: su event_name y
        event_date son una copia historica del momento de la compra (memoria 5.4).

        Solo acepta el pase del publicador (uso interno, memoria 7.2): un usuario con sesion no
        puede inyectar eventos llamando directamente al microservicio.
        """
        requerir_rol(ROL_PUBLICADOR)
        evento = domain_event.actual_instance
        data = evento.data
        datos = {"name": data.name, "date": data.var_date.isoformat(),
                 "end_date": data.end_date.isoformat() if data.end_date else data.var_date.isoformat(),
                 "status": data.status}
        if getattr(data, "location", None) is not None:      # EV-17 no trae location
            datos["location"] = data.location
        get_factory().getEventRefDAO().save_if_newer(data.event_id, datos, evento.aggregate_version)
