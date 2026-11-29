"""
Eventos de dominio que publica C4. Los DAO los guardan en outbox_c4 en la misma transaccion que
el cambio (ADR-13). El formato de `data` es el que espera C7 (c7-analitica.yaml).
"""
from .comun import evento_dominio


def espacio_actualizado(space, version):
    """EV-18 EspacioActualizado: C7 cuenta los espacios alquilables de cada evento."""
    return evento_dominio("C4", "EspacioActualizado", space.space_id, version, {
        "space_id": space.space_id, "event_id": space.event_id, "space_type": space.space_type.value,
        "rentable": space.space_type.value != "escenario", "price": space.price})


def alquiler_solicitado(rental, version):
    """EV-07 AlquilerSolicitado. El agregado es la solicitud (rental)."""
    return evento_dominio("C4", "AlquilerSolicitado", rental.rental_id, version, {
        "rental_id": rental.rental_id, "space_id": rental.space_id, "provider_id": rental.provider_id})


def espacio_alquilado(rental, version, space):
    """EV-08 EspacioAlquilado, al aprobar la solicitud."""
    return evento_dominio("C4", "EspacioAlquilado", rental.rental_id, version, {
        "rental_id": rental.rental_id, "space_id": rental.space_id, "event_id": space.event_id if space else "",
        "provider_id": rental.provider_id, "price": space.price if space else 0.0})


def alquiler_rechazado(rental, version):
    """EV-09 AlquilerRechazado, al rechazar la solicitud."""
    return evento_dominio("C4", "AlquilerRechazado", rental.rental_id, version, {
        "rental_id": rental.rental_id, "space_id": rental.space_id})
