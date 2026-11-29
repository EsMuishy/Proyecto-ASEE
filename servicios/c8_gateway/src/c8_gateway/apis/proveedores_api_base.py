# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from typing import List
from c8_gateway.models.error import Error
from c8_gateway.models.provider_public import ProviderPublic


class BaseProveedoresApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseProveedoresApi.subclasses = BaseProveedoresApi.subclasses + (cls,)
    async def list_providers(
        self,
    ) -> List[ProviderPublic]:
        """**Comunicación síncrona de tipo consulta:** C8 → C1 · &#x60;GET /providers&#x60;."""
        ...
