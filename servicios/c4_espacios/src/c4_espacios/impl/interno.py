"""Operaciones de C4 para otros componentes (tag Interno de c4-espacios.yaml)."""
from ..apis.interno_api_base import BaseInternoApi
from ..dao.factory import get_factory
from .comun import requerir_rol
from .llamadas import ROL_PUBLICADOR
from .reglas import orden_natural


class Interno(BaseInternoApi):

    async def list_event_stages(self, event_id):
        """I-05 (C2 -> C4): escenarios del evento, tambien de borradores (ADR-16). Sin 404."""
        requerir_rol()
        escenarios = [s for s in get_factory().getSpaceDAO().get_spaces(event_id)
                      if s.space_type.value == "escenario"]
        return sorted(escenarios, key=lambda s: orden_natural(s.space_id))

    async def ingest_domain_event(self, domain_event):
        """EV-17 EventoCreado, EV-03 EventoPublicado y EV-15 EventoModificado de C2 -> event_refs.

        Solo se aplica si su aggregate_version es mayor que la guardada (ADR-17); si no, se
        descarta y se responde 204 igualmente. Si cambia el nombre, se actualiza la cache
        event_name de los espacios del evento (memoria 5.4).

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
        aplicado, nombre_anterior = get_factory().getEventRefDAO().save_if_newer(
            data.event_id, datos, evento.aggregate_version)
        if aplicado and nombre_anterior is not None and nombre_anterior != data.name:
            get_factory().getSpaceDAO().set_event_name(data.event_id, data.name)
