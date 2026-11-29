"""Logica de negocio de los eventos de C2 (tag Eventos de c2-escaleta.yaml)."""
from ..apis.eventos_api_base import BaseEventosApi
from ..dao.conversion import a_fecha_corta
from ..dao.factory import get_factory
from ..models.event import Event
from .comun import ErrorApi, contexto_opcional, requerir_rol
from .eventos import evento_creado, evento_de_cambio
from .reglas import (VISIBLES_EVENTO, comprobar_fechas_evento, es_admin, evento_o_404, nuevo_id, paginar)


def _no_vacio(valor, campo):
    if valor is not None and not valor.strip():
        raise ErrorApi.datos_no_validos(f"El campo '{campo}' no puede estar vacío.",
                                        {"campos": {campo: "No puede estar vacío."}})


class Eventos(BaseEventosApi):

    async def list_events(self, name, date_from, date_to, status, limit, offset):
        contexto_opcional()                      # 401 si trae un pase que no es valido
        eventos = get_factory().getEventDAO().get_events()
        if es_admin():
            if status:
                eventos = [e for e in eventos if e.status.value == status.value]
        else:                                    # el filtro status se ignora (RN-C2-05)
            eventos = [e for e in eventos if e.status.value in VISIBLES_EVENTO]
        if name:
            eventos = [e for e in eventos if name.lower() in e.name.lower()]
        if date_from:
            eventos = [e for e in eventos if e.var_date >= date_from]
        if date_to:
            eventos = [e for e in eventos if e.var_date <= date_to]
        eventos.sort(key=lambda e: (e.var_date, e.name.lower()))
        return paginar(eventos, limit, offset)

    async def get_event(self, event_id):
        contexto_opcional()
        return evento_o_404(event_id, VISIBLES_EVENTO)

    async def create_event(self, event_create):
        requerir_rol("admin")
        _no_vacio(event_create.name, "name")
        _no_vacio(event_create.location, "location")
        fin = event_create.end_date or event_create.var_date
        comprobar_fechas_evento(event_create.var_date, fin)
        event = Event(event_id=nuevo_id("event", event_create.name), name=event_create.name,
                      date=event_create.var_date, end_date=fin, location=event_create.location,
                      description=event_create.description, image=event_create.image,
                      services=event_create.services or [], artists=[], status="draft",
                      price=event_create.price)
        return get_factory().getEventDAO().create_event(event, evento_creado)

    async def update_event(self, event_id, event_update):
        requerir_rol("admin")
        cambios = {k: v for k, v in event_update.model_dump(exclude_unset=True, by_alias=True, mode="json").items()
                   if v is not None}
        if not cambios:
            raise ErrorApi.datos_no_validos("Indica al menos un campo que modificar.")
        _no_vacio(cambios.get("name"), "name")
        _no_vacio(cambios.get("location"), "location")

        def preparar(event):
            if event.status.value == "finished":
                raise ErrorApi.conflicto("El evento ha finalizado y no admite cambios.")
            if cambios.get("status") == "published" and event.status.value != "draft":
                raise ErrorApi.conflicto("El evento ya está publicado.")        # RN-C2-07
            inicio = a_fecha_corta(cambios.get("date")) or event.var_date
            fin = a_fecha_corta(cambios.get("end_date")) or event.end_date or event.var_date
            comprobar_fechas_evento(inicio, fin)
            return cambios

        event = get_factory().getEventDAO().update_event(event_id, preparar, evento_de_cambio)
        if event is None:
            raise ErrorApi.no_encontrado("No existe el evento.")
        return event
