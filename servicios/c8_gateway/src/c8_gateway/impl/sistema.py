"""Estado del gateway (tag Sistema de c8-gateway.yaml): GET /status."""
from datetime import datetime, timezone

import httpx
from fastapi.responses import JSONResponse

from ..apis.sistema_api_base import BaseSistemaApi
from ..dao.factory import get_factory
from . import llamadas

ESPERA = 1.0          # segundos que se espera a cada microservicio al preguntarle si responde


def responde(codigo):
    """True si el microservicio contesta (cualquier respuesta HTTP que no sea un error de servidor)."""
    try:
        r = llamadas.cliente().get(f"{llamadas.direccion(codigo)}/openapi.json", timeout=ESPERA)
    except httpx.HTTPError:
        return False
    return r.status_code < 500


class Sistema(BaseSistemaApi):

    async def get_status(self):
        """Modo (firebase o memory) y si responde cada microservicio. Los campos `services` van ademas de
        los del esquema Status (un campo mas no rompe a quien lee solo los del YAML)."""
        firebase = get_factory().getAuthDAO().firebase_disponible()
        return JSONResponse(content={
            "app": "Subsonic API Gateway (C8)", "version": "1.2.0", "mode": "firebase" if firebase else "memory",
            "firebase_login": firebase, "time": datetime.now(timezone.utc).isoformat(),
            "services": {codigo: responde(codigo) for codigo in ("c1", "c2", "c3", "c4", "c5", "c6", "c7")}})
