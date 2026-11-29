"""Eventos de dominio que publica C1. El UserDAO los guarda en outbox_c1 junto con el cambio (ADR-13)."""
from .comun import evento_dominio


def evento(tipo, user, data):
    """tipo: UsuarioRegistrado (EV-01), RolCambiado (EV-02) o PreferenciasPrivacidadCambiadas (EV-16).
    aggregate_version es la version del usuario tras el cambio (ADR-17)."""
    return evento_dominio("C1", tipo, user.user_id, user.version, data)
