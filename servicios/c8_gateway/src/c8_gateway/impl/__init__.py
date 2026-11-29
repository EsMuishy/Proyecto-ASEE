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
from .comun import configurar as configurar_comun


def configurar(app):
    """Lo llama main.py. Hace lo de comun.py (errores, contexto firmado, publicador) y anade lo propio de
    C8: el middleware que guarda la cookie y el Bearer (sesion.py) y el encaminamiento /api/v1/cN/...
    (encaminamiento.py). Asi no hace falta tocar main.py."""
    configurar_comun(app)
    from .encaminamiento import router
    from .sesion import instalar_middleware
    instalar_middleware(app)
    app.include_router(router, prefix="/api/v1")

