# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field
from typing import List, Optional
from typing_extensions import Annotated
from c1_usuarios.models.error import Error
from c1_usuarios.models.provider_public import ProviderPublic
from c1_usuarios.models.service_type import ServiceType


class BaseProveedoresApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseProveedoresApi.subclasses = BaseProveedoresApi.subclasses + (cls,)
    async def list_providers(
        self,
        service_type: Annotated[Optional[ServiceType], Field(description="Filtra por tipo de servicio.")],
        limit: Annotated[Optional[Annotated[int, Field(le=100, strict=True, ge=1)]], Field(description="Número máximo de resultados.")],
        offset: Annotated[Optional[Annotated[int, Field(strict=True, ge=0)]], Field(description="Número de resultados a saltar (paginación).")],
    ) -> List[ProviderPublic]:
        """Solo expone nombre, tipo y descripción del servicio (RN-C1-04). No requiere comunicación con otros componentes."""
        ...
