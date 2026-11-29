from abc import ABC, abstractmethod


class InterfacePassDAO(ABC):
    """
    Coleccion passes y su subcoleccion passes/{pass_id}/shards/{0..19} con {quota, sold}: el cupo
    del abono repartido en fragmentos (ADR-18). Cada cambio del abono incrementa su version (ADR-17)
    y guarda su evento en outbox_c5 en la misma transaccion (ADR-13).
    Las ventas NO pasan por aqui: las hace TicketDAO sobre un solo fragmento (RN-C5-05).
    """

    @abstractmethod
    def get_passes(self, event_id=None):
        """Abonos (de un evento si se indica), como lista de ModelPass con su `available`."""

    @abstractmethod
    def get_pass(self, pass_id):
        """ModelPass o None si no existe."""

    @abstractmethod
    def get_shards(self, pass_id):
        """dict shard_id -> {"quota", "sold"} de los fragmentos del abono."""

    @abstractmethod
    def create_pass(self, model_pass, cupos, eventos):
        """Guarda el abono (version 1) y un fragmento por cada sub-cupo de `cupos` con sold 0.
        `eventos(model_pass, version)` devuelve los eventos."""

    @abstractmethod
    def update_pass(self, pass_id, preparar, eventos):
        """Modifica el abono en una transaccion que lee el abono y todos sus fragmentos.
        `preparar(model_pass, shards)` lanza ErrorApi si no se puede y devuelve
        (cambios del abono, nuevos sub-cupos {shard_id: quota} o None).
        Devuelve el ModelPass actualizado o None si no existe."""
