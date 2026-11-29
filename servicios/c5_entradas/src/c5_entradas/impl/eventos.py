"""
Eventos de dominio que publica C5. Los DAO los guardan en outbox_c5 en la misma transaccion que
el cambio (ADR-13). El formato de `data` es el que espera C7 (c7-analitica.yaml).
"""
from .comun import evento_dominio


def abono_actualizado(model_pass, version):
    """EV-19 AbonoActualizado: C7 conoce el cupo total de cada evento."""
    return evento_dominio("C5", "AbonoActualizado", model_pass.pass_id, version, {
        "pass_id": model_pass.pass_id, "event_id": model_pass.event_id, "name": model_pass.name,
        "price": model_pass.price, "quota": model_pass.quota})


def entrada_vendida(ticket):
    """EV-10 EntradaVendida. El agregado es la entrada, que nace con version 1."""
    return evento_dominio("C5", "EntradaVendida", ticket.ticket_id, 1, {
        "ticket_id": ticket.ticket_id, "user_id": ticket.user_id, "event_id": ticket.event_id,
        "pass_id": ticket.pass_id, "price": ticket.price})


def cancelacion_solicitada(ticket, version):
    """EV-11 CancelacionSolicitada."""
    return evento_dominio("C5", "CancelacionSolicitada", ticket.ticket_id, version, {
        "ticket_id": ticket.ticket_id, "user_id": ticket.user_id})


def entrada_cancelada(ticket, version):
    """EV-12 EntradaCancelada, al aprobar la cancelacion."""
    return evento_dominio("C5", "EntradaCancelada", ticket.ticket_id, version, {
        "ticket_id": ticket.ticket_id, "event_id": ticket.event_id, "pass_id": ticket.pass_id,
        "price": ticket.price})
