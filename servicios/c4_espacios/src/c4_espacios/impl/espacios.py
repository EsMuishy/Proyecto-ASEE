"""Logica de negocio de los espacios de C4 (tag Espacios de c4-espacios.yaml)."""
import uuid

from ..apis.espacios_api_base import BaseEspaciosApi
from ..dao.factory import get_factory
from ..models.space import Space
from .comun import ErrorApi, requerir_rol
from .eventos import espacio_actualizado
from .reglas import VISIBLES, comprobar_no_finalizado, es_admin, estado_evento, orden_natural, paginar

OBLIGATORIOS = ("location", "price")   # no se pueden dejar a null con PATCH


def publicar_ev18(space, version):
    return [espacio_actualizado(space, version)]


class Espacios(BaseEspaciosApi):

    async def list_spaces(self, event_id, space_type, max_size, location, max_price, status, limit, offset):
        espacios = get_factory().getSpaceDAO().get_spaces(event_id or None)
        if not es_admin():
            # Autenticacion opcional: sin contexto, client o provider no ven los borradores (RN-C2-05).
            eventos = get_factory().getEventRefDAO().get_events()
            espacios = [s for s in espacios if (eventos.get(s.event_id) or {}).get("status") in VISIBLES]
        if space_type:
            espacios = [s for s in espacios if s.space_type == space_type]
        if max_size is not None:
            espacios = [s for s in espacios if s.size is not None and s.size <= max_size]
        if location:
            espacios = [s for s in espacios if location.lower() in (s.location or "").lower()]
        if max_price is not None:
            espacios = [s for s in espacios if s.price <= max_price]
        if status:
            espacios = [s for s in espacios if s.status == status]
        espacios.sort(key=lambda s: orden_natural(s.space_id))
        return paginar(espacios, limit, offset)

    async def get_space(self, space_id):
        space = get_factory().getSpaceDAO().get_space(space_id)
        if space is None or (not es_admin() and estado_evento(space.event_id) not in VISIBLES):
            raise ErrorApi.no_encontrado("No existe el espacio.")
        return space

    async def create_space(self, space_create):
        requerir_rol("admin")
        ref = get_factory().getEventRefDAO().get_event(space_create.event_id)
        if ref is None:
            raise ErrorApi.conflicto("El evento todavía no está en la réplica event_refs. "
                                     "Si se acaba de crear, reinténtalo en unos segundos.")
        if ref.get("status") == "finished":
            raise ErrorApi.conflicto("El evento ha finalizado: no se le pueden añadir espacios (RN-C4-06).")
        if not space_create.location.strip():
            raise ErrorApi.datos_no_validos("La ubicación no puede estar vacía.", {"campos": {"location": "Obligatorio."}})
        space = Space(**space_create.model_dump(), space_id=f"space_{uuid.uuid4().hex[:8]}",
                      event_name=ref.get("name"), status="free", rented_by=None)
        get_factory().getSpaceDAO().create_space(space, publicar_ev18)
        return space

    async def update_space(self, space_id, space_update):
        requerir_rol("admin")
        cambios = space_update.model_dump(exclude_unset=True, mode="json")
        if not cambios:
            raise ErrorApi.datos_no_validos("Indica al menos un campo que modificar.")
        nulos = [campo for campo in OBLIGATORIOS if campo in cambios and cambios[campo] is None]
        if nulos:
            raise ErrorApi.datos_no_validos("Hay campos obligatorios vacíos.",
                                            {"campos": {campo: "No puede estar vacío." for campo in nulos}})

        def comprobar(space):
            comprobar_no_finalizado(space.event_id)
            return cambios

        space = get_factory().getSpaceDAO().update_space(space_id, comprobar, publicar_ev18)
        if space is None:
            raise ErrorApi.no_encontrado("No existe el espacio.")
        return space
