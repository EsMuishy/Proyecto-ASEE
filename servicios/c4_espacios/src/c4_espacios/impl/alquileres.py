"""Logica de negocio de los alquileres de C4 (tag Alquileres de c4-espacios.yaml)."""
import uuid
from datetime import datetime, timezone

from ..apis.alquileres_api_base import BaseAlquileresApi
from ..dao.factory import get_factory
from ..models.rental import Rental
from ..models.rental_detail import RentalDetail
from .comun import ErrorApi, requerir_rol
from .eventos import alquiler_rechazado, alquiler_solicitado, espacio_alquilado
from .reglas import estado_evento, paginar


def con_espacio(rental, space):
    return RentalDetail(**rental.model_dump(), space=space)


def con_espacios(rentals):
    """RentalDetail de cada solicitud, con su espacio (se leen todos de una vez)."""
    espacios = {s.space_id: s for s in get_factory().getSpaceDAO().get_spaces()}
    return [con_espacio(r, espacios.get(r.space_id)) for r in rentals]


def recientes_primero(detalles):
    return sorted(detalles, key=lambda r: r.requested_at, reverse=True)


class Alquileres(BaseAlquileresApi):

    async def request_rental(self, space_id, request_rental_request):
        """I-10. Solo proveedores (RN-C4-02), espacios free (RN-C4-01) que no sean escenarios
        (RN-C4-03) de eventos published (RN-C4-06). Solicitud + espacio + EV-07 juntos (RN-C4-05)."""
        ctx = requerir_rol("provider")
        comentario = request_rental_request.comment if request_rental_request else None

        def preparar(space):
            if space.space_type.value == "escenario":
                raise ErrorApi.conflicto("Los escenarios no se alquilan (RN-C4-03).")
            if estado_evento(space.event_id) != "published":
                raise ErrorApi.conflicto("Solo se pueden solicitar espacios de eventos publicados (RN-C4-06).")
            if space.status.value != "free":
                raise ErrorApi.conflicto("El espacio no está libre (RN-C4-01).")
            rental = Rental(rental_id=f"rental_{uuid.uuid4().hex[:12]}", space_id=space.space_id,
                            provider_id=ctx.user_id, status="pending", requested_at=datetime.now(timezone.utc),
                            provider_comment=comentario or None)
            cambios = {"status": "requested", "rented_by": ctx.user_id}
            return rental, cambios, [alquiler_solicitado(rental, 1)]

        rental = get_factory().getRentalDAO().request_rental(space_id, preparar)
        if rental is None:
            raise ErrorApi.no_encontrado("No existe el espacio.")
        return rental

    async def resolve_rental(self, rental_id, resolution):
        """I-10. Aprobar: espacio rented y EV-08. Rechazar: espacio free, rented_by vacio (RN-C4-04)
        y EV-09. Todo en la misma transaccion (RN-C4-05)."""
        ctx = requerir_rol("admin")

        def preparar(rental, space):
            if rental.status.value != "pending":
                raise ErrorApi.conflicto(f"La solicitud ya estaba resuelta ({rental.status.value}).")
            if space is not None and estado_evento(space.event_id) == "finished":
                raise ErrorApi.conflicto("El evento ha finalizado: la solicitud no se puede resolver (RN-C4-06).")
            cambios_rental = {"status": "approved" if resolution.approve else "rejected",
                              "resolved_at": datetime.now(timezone.utc).isoformat(),
                              "resolved_by": ctx.user_id, "comment": resolution.comment or None}
            if resolution.approve:
                return (cambios_rental, {"status": "rented"},
                        lambda r, version: [espacio_alquilado(r, version, space)])
            return (cambios_rental, {"status": "free", "rented_by": ""},
                    lambda r, version: [alquiler_rechazado(r, version)])

        resultado = get_factory().getRentalDAO().resolve_rental(rental_id, preparar)
        if resultado is None:
            raise ErrorApi.no_encontrado("No existe la solicitud.")
        rental, space = resultado
        return con_espacio(rental, space)

    async def list_rentals(self, status, event_id, limit, offset):
        requerir_rol("admin")
        estado = status.value if status else None
        detalles = con_espacios(get_factory().getRentalDAO().get_rentals(status=estado))
        if event_id:
            detalles = [d for d in detalles if d.space is not None and d.space.event_id == event_id]
        return paginar(recientes_primero(detalles), limit, offset)

    async def list_my_rentals(self):
        ctx = requerir_rol("provider")
        return recientes_primero(con_espacios(get_factory().getRentalDAO().get_rentals(provider_id=ctx.user_id)))

    async def get_rental(self, rental_id):
        ctx = requerir_rol("provider", "admin")
        rental = get_factory().getRentalDAO().get_rental(rental_id)
        if rental is None:
            raise ErrorApi.no_encontrado("No existe la solicitud.")
        if ctx.role != "admin" and rental.provider_id != ctx.user_id:
            raise ErrorApi.prohibido("Solo el proveedor que hizo la solicitud o un administrador pueden verla.")
        return con_espacio(rental, get_factory().getSpaceDAO().get_space(rental.space_id))
