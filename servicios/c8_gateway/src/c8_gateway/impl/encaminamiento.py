"""
Encaminamiento /api/v1/c1/... a /api/v1/c7/... (no esta en c8-gateway.yaml como operaciones).

Es lo que usa la web para la escaleta, el cambio de rol, el catalogo y las pantallas de gestion.
Para cada peticion C8 comprueba la sesion, mira los x-roles de esa operacion en el YAML del
microservicio (impl/permisos.py) y la reenvia con llamadas.reenviar, devolviendo la respuesta del otro
tal cual:
  - operacion que no existe en el microservicio, o de uso interno (x-internal-subsonic): 404
  - operacion con x-roles: 401 sin sesion, 403 si el rol no esta
  - operacion sin x-roles (publica o con autenticacion opcional): va con la sesion si la hay, si no, como visitante
Solo se reenvian cuerpos JSON.
"""
import json

from fastapi import APIRouter, Request

from . import llamadas
from .comun import ErrorApi
from .delegar import respuesta
from .permisos import buscar_operacion
from .sesion import usuario, usuario_opcional

router = APIRouter()

METODOS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
SERVICIOS = ("c1", "c2", "c3", "c4", "c5", "c6", "c7")


@router.api_route("/c{n}/{ruta:path}", methods=METODOS, include_in_schema=False)
async def encaminar(n: str, ruta: str, request: Request):
    codigo = f"c{n}"
    if codigo not in SERVICIOS:
        raise ErrorApi.no_encontrado("No existe ese componente.")
    operacion = buscar_operacion(codigo, request.method, ruta)
    if operacion is None or operacion["interno"]:
        raise ErrorApi.no_encontrado("La operación no existe.")
    ctx = usuario(*operacion["roles"]) if operacion["roles"] is not None else usuario_opcional()

    crudo = await request.body()
    try:
        cuerpo = json.loads(crudo) if crudo.strip() else None
    except ValueError:
        raise ErrorApi.datos_no_validos("El cuerpo de la petición debe ser JSON.")
    estado, datos = llamadas.reenviar(codigo, request.method, "/" + ruta, params=list(request.query_params.multi_items()),
                                      cuerpo=cuerpo, ctx=ctx)
    return respuesta(estado, datos)
