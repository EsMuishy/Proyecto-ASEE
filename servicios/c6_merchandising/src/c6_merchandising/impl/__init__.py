"""
Logica de negocio de este microservicio.

Cada modulo de esta carpeta implementa una de las clases Base*Api generadas en
apis/ (una subclase por clase base). openapi-generator importa automaticamente
todos los modulos de esta carpeta, asi que basta con crear el fichero.

Ejemplo (apis/perfil_api_base.py define BasePerfilApi):

    # impl/perfil.py
    from ..apis.perfil_api_base import BasePerfilApi
    from .comun import ErrorApi, requerir_rol

    class Perfil(BasePerfilApi):
        async def get_my_profile(self):
            ctx = requerir_rol("client", "provider", "admin")
            ...

Mientras una clase base no tenga subclase, sus operaciones responden
500 "Operación todavía no implementada".
"""
from .comun import configurar  # noqa: F401  (lo llama main.py)
