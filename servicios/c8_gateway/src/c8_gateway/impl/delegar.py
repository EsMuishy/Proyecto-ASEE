"""Piezas para repartir una operacion de C8 a otro microservicio."""
from urllib.parse import quote

from fastapi import Response
from fastapi.responses import JSONResponse

from . import llamadas


def seguro(valor):
    """Un identificador de la URL, sin que pueda colarse una barra ni otra ruta."""
    return quote(str(valor), safe="")


def sin_nulos(**params):
    return {k: (v.value if hasattr(v, "value") else v.isoformat() if hasattr(v, "isoformat") else v)
            for k, v in params.items() if v is not None}


def cuerpo_de(modelo):
    """Solo los campos que ha enviado el cliente. El user_id nunca viaja en el cuerpo (RN-C8-02):
    lo pone C8 en el contexto firmado."""
    if modelo is None:
        return None
    cuerpo = modelo.model_dump(mode="json", by_alias=True, exclude_unset=True)
    cuerpo.pop("user_id", None)
    return cuerpo


def respuesta(estado, cuerpo):
    """La respuesta del otro microservicio, con su mismo codigo (un 409 de C5 le llega igual al cliente).
    FastAPI deja pasar una Response aunque la ruta tenga modelo."""
    if estado == 204 or cuerpo is None:
        return Response(status_code=estado)
    return JSONResponse(status_code=estado, content=cuerpo)


def delegar(codigo, metodo, ruta, ctx=None, params=None, cuerpo=None):
    """Hace la llamada y devuelve la respuesta tal cual. Solo lanza 503 si el otro no responde."""
    estado, json = llamadas.reenviar(codigo, metodo, ruta, params=params, cuerpo=cuerpo, ctx=ctx)
    return respuesta(estado, json)
