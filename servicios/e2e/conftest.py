"""
Pruebas de extremo a extremo: arrancan los 8 microservicios de verdad, cada uno en su proceso y con
sus datos de prueba en memoria, en puertos 18000-18007 (para no chocar con los que tengas abiertos
con arrancar.py), y prueban las llamadas HTTP entre ellos y la entrega de eventos del publicador.

    python servicios/probar.py e2e
"""
import os
import subprocess
import sys
import time

import httpx
import pytest

SERVICIOS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SERVICIOS)
sys.path.insert(0, os.path.join(SERVICIOS, "c1_usuarios", "src"))
from generar import SERVICIOS as LISTA  # noqa: E402
from c1_usuarios.impl.comun import crear_token  # noqa: E402

PUERTOS = {codigo: 18000 + (puerto % 8000) for codigo, (_, _, puerto) in LISTA.items()}


def como(user_id, role):
    return {"Authorization": f"Bearer {crear_token(user_id, role)}"}


def esperar(condicion, segundos=8):
    """Repite condicion() hasta que devuelva algo verdadero (los eventos llegan en segundo plano)."""
    limite = time.monotonic() + segundos
    while True:
        resultado = condicion()
        if resultado or time.monotonic() > limite:
            return resultado
        time.sleep(0.1)


class Sistema:
    """Los 8 microservicios en sus procesos. Por defecto con los datos en memoria en los puertos 18000-18007;
    test_concurrencia.py lo usa con Firebase (otros puertos, otro entorno y varios procesos por servicio)."""

    def __init__(self, puertos=None, entorno=None, procesos_por_servicio=None):
        self.puertos = puertos or PUERTOS
        self.procesos = {}
        self.workers = procesos_por_servicio or {}
        self.http = httpx.Client(timeout=10)
        self.entorno = dict(os.environ, SUBSONIC_MODE="memory", SUBSONIC_LLAMADAS="http", SUBSONIC_PUBLICADOR="1",
                            SUBSONIC_PUBLICADOR_INTERVALO="0.2",
                            **{f"SUBSONIC_URL_{c.upper()}": f"http://127.0.0.1:{p}" for c, p in self.puertos.items()})
        self.entorno.update(entorno or {})

    def url(self, codigo, ruta):
        return f"http://127.0.0.1:{self.puertos[codigo]}/api/v1{ruta}"

    def arrancar(self, codigo):
        pkg = LISTA[codigo][1]
        src = os.path.join(SERVICIOS, pkg, "src")
        workers = ["--workers", str(self.workers[codigo])] if self.workers.get(codigo, 1) > 1 else []
        self.procesos[codigo] = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", f"{pkg}.main:app", "--host", "127.0.0.1", "--port", str(self.puertos[codigo]),
             "--log-level", "warning", *workers], cwd=src, env=dict(self.entorno, PYTHONPATH=src))

    def listo(self, codigo):
        def responde():
            try:
                return self.http.get(f"http://127.0.0.1:{self.puertos[codigo]}/openapi.json").status_code == 200
            except httpx.HTTPError:
                return False
        assert esperar(responde, 20), f"{codigo.upper()} no arranca"

    def parar(self, codigo):
        proceso = self.procesos.pop(codigo)
        proceso.terminate()
        proceso.wait(10)

    def get(self, codigo, ruta, headers=None, **params):
        return self.http.get(self.url(codigo, ruta), headers=headers, params=params)

    def post(self, codigo, ruta, cuerpo, headers=None):
        return self.http.post(self.url(codigo, ruta), json=cuerpo, headers=headers)

    def patch(self, codigo, ruta, cuerpo, headers=None):
        return self.http.patch(self.url(codigo, ruta), json=cuerpo, headers=headers)


@pytest.fixture(scope="session")
def sistema():
    s = Sistema()
    try:
        for codigo in LISTA:
            s.arrancar(codigo)
        for codigo in LISTA:
            s.listo(codigo)
        yield s
    finally:
        for codigo in list(s.procesos):
            s.parar(codigo)
