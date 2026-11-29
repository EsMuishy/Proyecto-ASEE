"""Operaciones de C3 para otros componentes (tag Interno de c3-catalogo.yaml)."""
from ..apis.interno_api_base import BaseInternoApi
from ..dao.factory import get_factory
from ..models.artist_validation import ArtistValidation
from ..models.slot_modificado_event import SlotModificadoEvent
from .comun import requerir_rol
from .llamadas import ROL_PUBLICADOR


class Interno(BaseInternoApi):

    async def validate_artist(self, artist_id):
        """I-06 (C2 -> C3): existe solo si el artista existe y esta activo (RN-C3-03)."""
        requerir_rol()
        artist = get_factory().getArtistDAO().get_artist(artist_id)
        if artist is None or artist.status.value != "active":
            return ArtistValidation(exists=False, name=None)
        return ArtistValidation(exists=True, name=artist.name)

    async def ingest_domain_event(self, domain_event):
        """EV-04 SlotProgramado y EV-05 SlotModificado de C2 -> replica artist_slots.

        Un cambio solo se aplica si su aggregate_version es mayor que la guardada
        para ese slot (ADR-17); si no, se ignora y se responde 204 igualmente.
        Solo acepta el pase del publicador (403 a cualquier otro rol, aunque llame sin pasar por C8).
        """
        requerir_rol(ROL_PUBLICADOR)
        evento = domain_event.actual_instance
        slots = get_factory().getArtistSlotDAO()
        datos, version = evento.data, evento.aggregate_version

        slots.save_slot_if_newer(datos.artist_id, datos.slot_id, datos.status, version)
        if isinstance(evento, SlotModificadoEvent) and datos.previous_artist_id:
            # RN-C3-04: en el artista anterior el slot queda 'moved' con la misma version.
            slots.save_slot_if_newer(datos.previous_artist_id, datos.slot_id, "moved", version)
