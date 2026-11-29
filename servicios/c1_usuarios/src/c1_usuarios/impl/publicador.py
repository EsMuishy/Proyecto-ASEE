"""
publicador.py — Publicador del outbox (ADR-13, memoria 6.4). Igual en los 8 microservicios.

Cada productor (C1 a C6) guarda sus eventos en outbox_cN en la misma transaccion que el cambio.
Este publicador corre dentro del propio microservicio, en un hilo, y cada SUBSONIC_PUBLICADOR_INTERVALO
segundos (1 por defecto):

  1. lee los eventos pendientes de su outbox (sin published_at), del mas antiguo al mas nuevo;
  2. los envia con POST /api/v1/domain-events a cada consumidor de CONSUMIDORES (sacado de los YAML);
  3. cuando todos los consumidores de un evento lo han aceptado (2xx), lo marca con published_at.

Entrega "al menos una vez": si un consumidor no responde, se reintenta en la siguiente vuelta y
los demas no esperan. Un consumidor que falla deja de recibir en esa vuelta, para no
desordenarle los eventos. Los consumidores son idempotentes (event_uuid y aggregate_version,
ADR-17), asi que un duplicado no hace dano. Si un consumidor responde 400 el evento no vale para
el y no se reintenta: se deja escrito en el log.

Solo arranca si SUBSONIC_PUBLICADOR=1 (lo pone servicios/arrancar.py) y el microservicio tiene
outbox; las pruebas no lo ponen, asi que no hacen llamadas de red.
"""
import json
import logging
import os
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import httpx

from .llamadas import NOMBRES, cliente, pase_publicador, url

log = logging.getLogger("uvicorn.error.publicador")     # sale con el resto de mensajes de uvicorn

# Tipo de evento -> microservicios que lo consumen (POST /domain-events de cada YAML).
CONSUMIDORES = {
    # C1
    "UsuarioRegistrado": ["c7"],                       # EV-01
    "RolCambiado": ["c8", "c7"],                       # EV-02 (C8 cierra las sesiones del usuario)
    "PreferenciasPrivacidadCambiadas": ["c7"],         # EV-16
    # C2
    "EventoCreado": ["c4", "c5"],                      # EV-17 (borradores, ADR-16)
    "EventoPublicado": ["c4", "c5", "c7"],             # EV-03
    "EventoModificado": ["c4", "c5", "c7"],            # EV-15
    "SlotProgramado": ["c3", "c7"],                    # EV-04
    "SlotModificado": ["c3", "c7"],                    # EV-05
    # C3
    "ArtistaActualizado": ["c7"],                      # EV-06
    # C4
    "AlquilerSolicitado": ["c7"],                      # EV-07
    "EspacioAlquilado": ["c7"],                        # EV-08
    "AlquilerRechazado": ["c7"],                       # EV-09
    "EspacioActualizado": ["c7"],                      # EV-18
    # C5
    "EntradaVendida": ["c7"],                          # EV-10
    "CancelacionSolicitada": ["c7"],                   # EV-11
    "EntradaCancelada": ["c7"],                        # EV-12
    "AbonoActualizado": ["c7"],                        # EV-19
    # C6
    "PedidoRealizado": ["c7"],                         # EV-13
    "StockAgotado": ["c7"],                            # EV-14
}

INTERVALO = float(os.environ.get("SUBSONIC_PUBLICADOR_INTERVALO", "1"))


def ahora():
    return datetime.now(timezone.utc).isoformat()


class Publicador:

    def __init__(self, outbox):
        """outbox: funcion que devuelve el OutboxDAO (cada vuelta pide uno nuevo a la factoria)."""
        self.outbox = outbox
        self.entregados = {}          # event_uuid -> consumidores que ya lo han aceptado
        self.caidos = set()           # para avisar una vez cuando uno deja de responder y cuando vuelve

    def pasada(self):
        """Una vuelta. Devuelve cuantos eventos ha terminado de entregar."""
        dao = self.outbox()
        fallan = set()
        terminados = 0
        for evento in dao.get_pending():
            destinos = CONSUMIDORES.get(evento.get("type"), [])
            hechos = self.entregados.setdefault(evento["event_uuid"], set())
            for codigo in destinos:
                if codigo in hechos or codigo in fallan:
                    continue
                if self.enviar(codigo, evento):
                    hechos.add(codigo)
                else:
                    fallan.add(codigo)
            if hechos.issuperset(destinos):
                dao.mark_published(evento["event_uuid"], ahora())
                self.entregados.pop(evento["event_uuid"], None)
                terminados += 1
        return terminados

    def enviar(self, codigo, evento):
        """POST del evento a un consumidor. True si ya no hay que reintentarlo."""
        cuerpo = {k: v for k, v in evento.items() if k != "published_at"}
        try:
            r = cliente().post(url(codigo, "/domain-events"), content=json.dumps(cuerpo, default=str),
                               headers={**pase_publicador(), "Content-Type": "application/json"})
        except httpx.HTTPError:
            return self._caido(codigo, "no responde")
        if 200 <= r.status_code < 300:
            if codigo in self.caidos:
                self.caidos.discard(codigo)
                log.info("Publicador: %s vuelve a recibir eventos.", NOMBRES[codigo])
            return True
        if r.status_code == 400:
            log.error("Publicador: %s rechaza %s %s (no se reintenta): %s", NOMBRES[codigo], evento.get("type"),
                      evento["event_uuid"], r.text[:300])
            return True
        return self._caido(codigo, f"responde {r.status_code}")

    def _caido(self, codigo, motivo):
        if codigo not in self.caidos:
            self.caidos.add(codigo)
            log.warning("Publicador: %s %s; se reintentará.", NOMBRES[codigo], motivo)
        return False

    def bucle(self, parar):
        while True:
            try:
                self.pasada()
            except Exception:                        # noqa: BLE001 - el hilo no debe morir
                log.exception("Publicador: fallo leyendo o marcando el outbox")
            if parar.wait(INTERVALO):
                return


def _outbox_propio():
    """El OutboxDAO de este microservicio, o None si no tiene (C7 y C8)."""
    try:
        from ..dao.factory import get_factory
    except ImportError:
        return None
    factoria = get_factory()
    return factoria.getOutboxDAO if hasattr(factoria, "getOutboxDAO") else None


def instalar(app):
    """Lo llama comun.configurar(app): arranca el publicador con la aplicacion y lo para con ella."""
    if os.environ.get("SUBSONIC_PUBLICADOR") != "1":
        return
    anterior = app.router.lifespan_context

    @asynccontextmanager
    async def ciclo(aplicacion):
        outbox = _outbox_propio()
        parar = threading.Event()
        if outbox is not None:
            threading.Thread(target=Publicador(outbox).bucle, args=(parar,), daemon=True,
                             name="publicador").start()
            log.info("Publicador del outbox en marcha (cada %ss).", INTERVALO)
        try:
            async with anterior(aplicacion) as estado:
                yield estado
        finally:
            parar.set()

    app.router.lifespan_context = ciclo
