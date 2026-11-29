"""Logica de negocio de los abonos de C5 (tag Abonos de c5-entradas.yaml)."""
import uuid

from ..apis.abonos_api_base import BaseAbonosApi
from ..dao.factory import get_factory
from ..models.model_pass import ModelPass
from .comun import ErrorApi, contexto_opcional, requerir_rol
from .cupo import redistribuir, repartir
from .eventos import abono_actualizado
from .reglas import VISIBLES, comprobar_no_finalizado, evento, orden_natural

OBLIGATORIOS = ("name", "price", "quota")   # no se pueden dejar a null con PATCH


def publicar_ev19(model_pass, version):
    return [abono_actualizado(model_pass, version)]


class Abonos(BaseAbonosApi):

    async def list_event_passes(self, event_id):
        """Autenticacion opcional: los no admin solo ven abonos de eventos published o finished.
        Sin 404: si el evento no existe o no es visible, lista vacia."""
        ctx = contexto_opcional()
        if not (ctx and ctx.role == "admin") and (evento(event_id) or {}).get("status") not in VISIBLES:
            return []
        abonos = get_factory().getPassDAO().get_passes(event_id)
        return sorted(abonos, key=lambda p: orden_natural(p.pass_id))

    async def get_pass(self, pass_id):
        model_pass = get_factory().getPassDAO().get_pass(pass_id)
        if model_pass is None:
            raise ErrorApi.no_encontrado("No existe el abono.")
        return model_pass

    async def create_pass(self, pass_create):
        requerir_rol("admin")
        ref = evento(pass_create.event_id)
        if ref is None:
            raise ErrorApi.conflicto("El evento todavía no está en la réplica event_refs. "
                                     "Si se acaba de crear, reinténtalo en unos segundos.")
        if ref.get("status") == "finished":
            raise ErrorApi.conflicto("El evento ha finalizado: no se le pueden crear abonos.")
        if not pass_create.name.strip():
            raise ErrorApi.datos_no_validos("El nombre no puede estar vacío.", {"campos": {"name": "Obligatorio."}})
        model_pass = ModelPass(**pass_create.model_dump(), pass_id=f"pass_{uuid.uuid4().hex[:8]}",
                               available=pass_create.quota)
        get_factory().getPassDAO().create_pass(model_pass, repartir(pass_create.quota), publicar_ev19)
        return model_pass

    async def update_pass(self, pass_id, pass_update):
        """RN-C5-02: el precio nuevo no toca las entradas vendidas (guardan su precio).
        Si cambia quota, se reparte entre los fragmentos en la misma transaccion (ADR-18)."""
        requerir_rol("admin")
        cambios = pass_update.model_dump(exclude_unset=True, mode="json")
        if not cambios:
            raise ErrorApi.datos_no_validos("Indica al menos un campo que modificar.")
        nulos = [campo for campo in OBLIGATORIOS if campo in cambios and cambios[campo] is None]
        if nulos or ("name" in cambios and not str(cambios["name"] or "x").strip()):
            campos = {campo: "No puede estar vacío." for campo in nulos or ["name"]}
            raise ErrorApi.datos_no_validos("Hay campos obligatorios vacíos.", {"campos": campos})

        def preparar(model_pass, shards):
            comprobar_no_finalizado(model_pass.event_id)
            cupos = redistribuir(shards, cambios["quota"]) if "quota" in cambios and shards else None
            return cambios, cupos

        model_pass = get_factory().getPassDAO().update_pass(pass_id, preparar, publicar_ev19)
        if model_pass is None:
            raise ErrorApi.no_encontrado("No existe el abono.")
        return model_pass
