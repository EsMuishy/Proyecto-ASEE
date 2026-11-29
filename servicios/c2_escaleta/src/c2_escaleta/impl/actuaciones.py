"""Logica de negocio de las actuaciones de C2 (tag Actuaciones de c2-escaleta.yaml)."""
from ..apis.actuaciones_api_base import BaseActuacionesApi
from ..dao.factory import get_factory
from ..models.lineup import Lineup
from ..models.lineup_days_inner import LineupDaysInner
from ..models.lineup_days_inner_stages_inner import LineupDaysInnerStagesInner
from ..models.slot import Slot
from .clientes import get_clientes
from .comun import ErrorApi, contexto_opcional, requerir_rol
from .eventos import slot_modificado, slot_programado
from .reglas import (VISIBLES_ESCALETA, a_utc, comprobar_horario, comprobar_solapes, evento_o_404,
                     evento_visible, nuevo_id)

TRANSICIONES = {"scheduled": {"confirmed", "cancelled"}, "confirmed": {"cancelled"}, "cancelled": set()}   # RN-C2-08


def comprobar_transicion(slot, nuevo_estado):
    """409 si la actuacion esta cancelada (estado final) o la transicion de estado no esta permitida."""
    actual = slot.status.value
    if actual == "cancelled":
        raise ErrorApi.conflicto("Una actuación cancelada no se puede modificar.")
    if nuevo_estado and nuevo_estado != actual and nuevo_estado not in TRANSICIONES[actual]:
        raise ErrorApi.conflicto(f"Transición de estado no permitida: de {actual} a {nuevo_estado}.")


def validar_escenario(event_id, stage_id):
    """I-05 (C2 -> C4): 409 si no es un espacio de tipo escenario de este evento; 503 si C4 no responde."""
    if stage_id not in get_clientes().escenarios(event_id):
        raise ErrorApi.conflicto("El escenario no es un espacio de tipo escenario de este evento.")


def validar_artista(artist_id):
    """I-06 (C2 -> C3): nombre del artista; 409 si no existe o esta archivado; 503 si C3 no responde."""
    existe, nombre = get_clientes().validar_artista(artist_id)
    if not existe:
        raise ErrorApi.conflicto("El artista no existe o está archivado.")
    return nombre


def _slots_visibles(event_id):
    evento_o_404(event_id, VISIBLES_ESCALETA)
    return sorted(get_factory().getSlotDAO().get_slots(event_id=event_id), key=lambda s: (s.start, s.slot_id))


class Actuaciones(BaseActuacionesApi):

    async def list_event_slots(self, event_id, day, stage_id, artist_id):
        contexto_opcional()
        slots = _slots_visibles(event_id)
        if day:
            slots = [s for s in slots if s.start.date() == day]
        if stage_id:
            slots = [s for s in slots if s.stage_id == stage_id]
        if artist_id:
            slots = [s for s in slots if s.artist_id == artist_id]
        return slots

    async def get_lineup(self, event_id):
        contexto_opcional()
        dias = {}
        for slot in _slots_visibles(event_id):
            dias.setdefault(slot.start.date(), {}).setdefault(slot.stage_id, []).append(slot)
        return Lineup(event_id=event_id, days=[
            LineupDaysInner(date=dia, stages=[LineupDaysInnerStagesInner(stage_id=stage, slots=slots)
                                              for stage, slots in sorted(escenarios.items())])
            for dia, escenarios in sorted(dias.items())])

    async def get_slot(self, slot_id):
        contexto_opcional()
        slot = get_factory().getSlotDAO().get_slot(slot_id)
        event = get_factory().getEventDAO().get_event(slot.event_id) if slot else None
        if slot is None or event is None or not evento_visible(event, VISIBLES_ESCALETA):
            raise ErrorApi.no_encontrado("No existe la actuación.")
        return slot

    async def create_slot(self, event_id, slot_create):
        requerir_rol("admin")
        event = evento_o_404(event_id)
        if event.status.value == "finished":
            raise ErrorApi.conflicto("El evento ha finalizado y no admite actuaciones.")
        start, end = a_utc(slot_create.start), a_utc(slot_create.end)
        comprobar_horario(event, start, end)                                  # RN-C2-03
        validar_escenario(event_id, slot_create.stage_id)                     # I-05, RN-C2-04
        nombre = validar_artista(slot_create.artist_id)                       # I-06, RN-C3-03
        slot = Slot(slot_id=nuevo_id("slot"), event_id=event_id, stage_id=slot_create.stage_id,
                    artist_id=slot_create.artist_id, artist_name=nombre, start=start, end=end,
                    status="scheduled")

        def comprobar(en_escenario, del_artista):
            comprobar_solapes(start, end, en_escenario, del_artista)          # RN-C2-01, RN-C2-02
        return get_factory().getSlotDAO().create_slot(slot, comprobar, slot_programado)

    async def update_slot(self, slot_id, slot_update):
        requerir_rol("admin")
        pedido = {k: v for k, v in slot_update.model_dump(exclude_unset=True).items() if v is not None}
        if not pedido:
            raise ErrorApi.datos_no_validos("Indica al menos un campo que modificar.")
        if "status" in pedido:
            pedido["status"] = pedido["status"].value
        slots = get_factory().getSlotDAO()
        slot = slots.get_slot(slot_id)
        event = get_factory().getEventDAO().get_event(slot.event_id) if slot else None
        if slot is None or event is None:
            raise ErrorApi.no_encontrado("No existe la actuación.")
        if event.status.value == "finished":
            raise ErrorApi.conflicto("El evento ha finalizado y no admite cambios.")
        comprobar_transicion(slot, pedido.get("status"))

        stage_id = pedido.get("stage_id", slot.stage_id)
        artist_id = pedido.get("artist_id", slot.artist_id)
        start = a_utc(pedido["start"]) if "start" in pedido else slot.start
        end = a_utc(pedido["end"]) if "end" in pedido else slot.end
        if "start" in pedido or "end" in pedido:
            comprobar_horario(event, start, end)                              # RN-C2-03
        nombre = slot.artist_name
        if stage_id != slot.stage_id:
            validar_escenario(slot.event_id, stage_id)                        # I-05, RN-C2-04
        if artist_id != slot.artist_id:
            nombre = validar_artista(artist_id)                               # I-06, RN-C3-03

        def preparar(actual, vecinos):
            comprobar_transicion(actual, pedido.get("status"))
            estado = pedido.get("status", actual.status.value)
            if estado != "cancelled":                                         # un slot cancelado no ocupa nada
                en_escenario, del_artista = vecinos(stage_id, artist_id)
                comprobar_solapes(start, end, en_escenario, del_artista)      # RN-C2-01, RN-C2-02
            cambios = {"stage_id": stage_id, "artist_id": artist_id, "artist_name": nombre,
                       "start": start.isoformat(), "end": end.isoformat(), "status": estado}
            return cambios, (actual.artist_id if artist_id != actual.artist_id else None)

        resultado = slots.update_slot(slot_id, preparar, slot_modificado)
        if resultado is None:
            raise ErrorApi.no_encontrado("No existe la actuación.")
        return resultado
