"""
Pruebas de las reglas de la web que salieron al probarla sobre los microservicios
(semana 3): quien ve cada boton y la API de cancelaciones. En modo memoria.

Ejecutar desde la carpeta subsonic/:
    python -m pytest -v tests/test_web_reglas.py
"""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("SUBSONIC_MODE", "memory")

from fastapi.testclient import TestClient   # noqa: E402

from controller.controller import app        # noqa: E402
from model.dao.memory import memory_store as store   # noqa: E402


def entrar(rol):
    web = TestClient(app)
    web.get(f"/demo-login/{rol}", follow_redirects=False)
    return web


@pytest.fixture
def admin():
    return entrar("admin")


@pytest.fixture
def cliente():
    return entrar("client")


@pytest.fixture
def proveedor():
    return entrar("provider")


# ------------------------------------------------------------------ botones de compra
@pytest.mark.parametrize("ruta", ["/tienda", "/merch", "/events/event_brasil"])
def test_el_admin_no_ve_boton_de_comprar(admin, ruta):
    html = admin.get(ruta).text
    assert "onclick=\"buy" not in html and "Solo los clientes pueden comprar" in html


@pytest.mark.parametrize("ruta", ["/tienda", "/merch"])
def test_el_cliente_si_ve_boton_de_comprar(cliente, ruta):
    assert "onclick=\"buy" in cliente.get(ruta).text


def test_el_admin_no_puede_comprar(admin):
    assert admin.post("/tickets/buy", json={"pass_id": "pass3"}).status_code == 403
    assert admin.post("/merch/buy", json={"merch_id": "merch1"}).status_code == 403


# ------------------------------------------------------------------ alquiler
def test_espacio_de_evento_finalizado_no_se_alquila(proveedor):
    store.SPACES["space1"]["status"] = "free"            # otras pruebas lo alquilan
    html = proveedor.get("/spaces/space1").text          # Belgium ya ha pasado
    assert "onclick=\"rentSpace" not in html and "El evento ha finalizado" in html


def test_espacio_libre_de_evento_abierto_si(proveedor):
    store.SPACES["space3"]["status"] = "free"
    html = proveedor.get("/spaces/space3").text
    assert "onclick=\"rentSpace('space3')\"" in html


def test_el_admin_no_ve_boton_de_alquilar(admin):
    store.SPACES["space3"]["status"] = "free"
    html = admin.get("/spaces/space3").text
    assert "onclick=\"rentSpace" not in html and "Solo los proveedores" in html
    assert admin.post("/spaces/space3/rent").status_code == 403


# ------------------------------------------------------------------ cancelaciones
def test_no_se_ofrece_cancelar_entradas_de_eventos_pasados(cliente):
    belgium = [t for t in store.TICKETS.values()
               if t["user_id"] == "demo_client" and t["event_id"] == "event_belgium"]
    assert belgium, "los datos de ejemplo tienen una entrada de Belgium"
    html = cliente.get("/my-tickets").text
    assert f"cancelTicket('{belgium[0]['id']}')" not in html


def test_api_admin_resuelve_una_cancelacion(admin, cliente):
    compra = cliente.post("/tickets/buy", json={"pass_id": "pass3"}).json()
    tid = compra["ticket_id"]
    assert cliente.post(f"/api/v1/tickets/{tid}/cancellation").status_code == 200
    r = admin.post(f"/api/v1/admin/cancellations/{tid}/resolution", json={"approve": True})
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    # Ya no está pendiente: 409.
    r = admin.post(f"/api/v1/admin/cancellations/{tid}/resolution", json={"approve": True})
    assert r.status_code == 409


def test_api_cancelacion_de_entrada_que_no_existe_da_404(admin):
    r = admin.post("/api/v1/admin/cancellations/no_existe/resolution", json={"approve": True})
    assert r.status_code == 404


# ------------------------------------------------------------------ servicio caido (503) frente a no existe (404)
@pytest.mark.parametrize("ruta", ["/events/no_existe", "/artists/no_existe", "/spaces/no_existe"])
def test_detalle_que_no_existe_da_404(cliente, ruta):
    assert cliente.get(ruta).status_code == 404


@pytest.mark.parametrize("ruta", ["/events/event_brasil", "/artists/artist_nova", "/spaces/space4"])
def test_detalle_con_un_servicio_caido_da_503_y_no_404(cliente, ruta, monkeypatch):
    """En modo microservicios, si C8 responde 503 (por ejemplo C3 caido al componer el evento) los DAO
    devuelven {} y data_error() es True: la pagina debe decir que no esta disponible, no que no existe."""
    from controller import controller as ctrl
    vacio = json.dumps({})
    monkeypatch.setattr(ctrl.mymodelcomponent, "get_event_detail",
                        lambda _id: json.dumps({"event": {}, "passes": [], "artists": []}))
    monkeypatch.setattr(ctrl.mymodelcomponent, "get_artist", lambda _id: vacio)
    monkeypatch.setattr(ctrl.mymodelcomponent, "get_space", lambda _id: vacio)
    monkeypatch.setattr(ctrl.myviewcomponent, "data_error", lambda: True)
    r = cliente.get(ruta)
    assert r.status_code == 503 and "No disponible ahora mismo" in r.text
    assert "No hemos podido cargar todos los datos" not in r.text      # sin el aviso repetido
