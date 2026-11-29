"""
Eventos de dominio que publica C2. Los DAO los guardan en outbox_c2 en la misma transaccion que el
cambio (ADR-13, RN-C2-09). El formato de `data` es el que esperan C3, C4, C5 y C7 en sus YAML.
"""
from .comun import evento_dominio


def _datos_evento(event):
    return {"event_id": event.event_id, "name": event.name, "date": event.var_date.isoformat(),
            "end_date": (event.end_date or event.var_date).isoformat()}


def evento_creado(event, version):
    """EV-17 EventoCreado: C4 y C5 dan de alta el borrador en su replica event_refs (ADR-16)."""
    return evento_dominio("C2", "EventoCreado", event.event_id, version,
                          {**_datos_evento(event), "status": "draft"})


def evento_de_cambio(antes, despues, version):
    """EV-03 EventoPublicado si el evento pasa de draft a published; EV-15 EventoModificado en
    cualquier otro cambio (tambien en borrador, RN-C2-06)."""
    publicado = antes.status.value == "draft" and despues.status.value == "published"
    tipo = "EventoPublicado" if publicado else "EventoModificado"
    return evento_dominio("C2", tipo, despues.event_id, version,
                          {**_datos_evento(despues), "location": despues.location, "status": despues.status.value})


def _datos_slot(slot):
    return {"slot_id": slot.slot_id, "event_id": slot.event_id, "artist_id": slot.artist_id,
            "stage_id": slot.stage_id, "start": slot.start.isoformat(), "end": slot.end.isoformat(),
            "status": slot.status.value}


def slot_programado(slot, version):
    """EV-04 SlotProgramado, con la actuacion completa."""
    return evento_dominio("C2", "SlotProgramado", slot.slot_id, version, _datos_slot(slot))


def slot_modificado(slot, version, artista_anterior=None):
    """EV-05 SlotModificado, con la actuacion completa y, si cambia el artista, previous_artist_id
    para que C3 marque el slot como `moved` en el artista anterior (RN-C3-04)."""
    datos = _datos_slot(slot)
    if artista_anterior:
        datos["previous_artist_id"] = artista_anterior
    return evento_dominio("C2", "SlotModificado", slot.slot_id, version, datos)
