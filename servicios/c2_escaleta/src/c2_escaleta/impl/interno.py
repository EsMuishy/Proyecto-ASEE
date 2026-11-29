"""Operaciones de C2 para otros componentes (tag Interno de c2-escaleta.yaml)."""
from ..apis.interno_api_base import BaseInternoApi
from ..dao.factory import get_factory
from .comun import requerir_rol


class Interno(BaseInternoApi):

    async def list_artist_slots(self, artist_id, only_active):
        """I-12 (C7 -> C2): actuaciones del artista. Sin 404: los artistas pertenecen a C3."""
        requerir_rol()
        slots = get_factory().getSlotDAO().get_slots(artist_id=artist_id)
        if only_active is None or only_active:               # por defecto, sin las canceladas
            slots = [s for s in slots if s.status.value != "cancelled"]
        return sorted(slots, key=lambda s: (s.start, s.slot_id))
