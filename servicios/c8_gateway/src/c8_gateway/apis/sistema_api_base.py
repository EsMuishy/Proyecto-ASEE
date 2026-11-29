# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from c8_gateway.models.error import Error
from c8_gateway.models.status import Status


class BaseSistemaApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseSistemaApi.subclasses = BaseSistemaApi.subclasses + (cls,)
    async def get_status(
        self,
    ) -> Status:
        """C8 pregunta a cada microservicio (C1 a C7) si responde y lo devuelve en el campo services; no necesita sesión."""
        ...
