"""
Pruebas de la Práctica 1.2 (OpenAPI).

  1. Las 8 especificaciones de openapi/ son OpenAPI 3.0 válidas.
  2. Los ejemplos de cada especificación cumplen su propio esquema.
  3. CONTRATO: la API implementada (/api/v1, componente C8) tiene todas las operaciones de
     openapi/c8-gateway.yaml y sus respuestas cumplen el esquema y el código documentados.
     c8-gateway.yaml describe el diseño de la memoria v1.2; las diferencias que el código aún
     tiene con él son ajustes pendientes de la sección 9.2 y se declaran en PENDIENTES, de modo
     que cualquier otra diferencia hace fallar la prueba.

Ejecutar desde la carpeta subsonic/:
    pip install -r requirements-dev.txt
    python -m pytest -v tests
"""
import copy
import glob
import os
import re
import sys

import jsonschema
import pytest
import yaml
from openapi_spec_validator import validate as validate_spec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["SUBSONIC_MODE"] = "memory"          # las pruebas no tocan Firebase
os.environ["ALLOW_DEMO_LOGIN"] = "1"

SPEC_FILES = sorted(glob.glob(os.path.join(ROOT, "openapi", "*.yaml")))


def load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def to_jsonschema(node, root):
    """Resuelve $ref y traduce 'nullable' de OpenAPI 3.0 a JSON Schema."""
    if isinstance(node, dict):
        if "$ref" in node:
            target = root
            for part in node["$ref"][2:].split("/"):
                target = target[part]
            return to_jsonschema(target, root)
        out = {k: to_jsonschema(v, root) for k, v in node.items() if k != "example"}
        if out.pop("nullable", False):
            if "type" in out:
                out["type"] = [out["type"], "null"]
            if "enum" in out:
                out["enum"] = out["enum"] + [None]
            if "allOf" in out:
                out = {"anyOf": [{"type": "null"}, {"allOf": out.pop("allOf")}]}
        return out
    if isinstance(node, list):
        return [to_jsonschema(x, root) for x in node]
    return node


# ------------------------------------------------------------------ 1 y 2
def test_hay_ocho_especificaciones():
    assert len(SPEC_FILES) == 8


@pytest.mark.parametrize("path", SPEC_FILES, ids=os.path.basename)
def test_especificacion_valida(path):
    validate_spec(load(path))


@pytest.mark.parametrize("path", SPEC_FILES, ids=os.path.basename)
def test_ejemplos_cumplen_esquema(path):
    spec = load(path)
    fmt = jsonschema.FormatChecker()
    for p, item in spec["paths"].items():
        for method, o in item.items():
            if method == "parameters":
                continue
            blocks = []
            if "requestBody" in o:
                blocks.append(o["requestBody"]["content"].get("application/json"))
            blocks += [r.get("content", {}).get("application/json")
                       for r in o["responses"].values() if "$ref" not in r]
            for b in blocks:
                if b and "example" in b:
                    jsonschema.validate(b["example"], to_jsonschema(b["schema"], spec),
                                        format_checker=fmt)


# ------------------------------------------------------------------ 3. contrato del gateway
GATEWAY = load(os.path.join(ROOT, "openapi", "c8-gateway.yaml"))
PREFIX = "/api/v1"

# Diferencias entre el diseño (c8-gateway.yaml) y el código actual que la memoria v1.2 ya recoge
# como ajustes pendientes (sección 9.2). La prueba de contrato solo tolera estas.
RUTAS_PENDIENTES = {
    "POST /admin/rentals/{rental_id}/resolution": "A-06: hoy se resuelve por space_id",
    "POST /domain-events": "A-07 y A-10: receptor de EV-02 RolCambiado",
}
RUTA_ALQUILER_HOY = "/admin/rentals/{space_id}/resolution"      # A-06: ruta actual, por space_id
OPERACIONES_ALQUILER = [("post", "/spaces/{space_id}/rentals"), ("get", "/me/rentals"),
                        ("get", "/admin/rentals"), ("post", RUTA_ALQUILER_HOY)]


def gateway_hoy():
    """Copia de c8-gateway.yaml con los ajustes pendientes aplicados al revés (lo que hay hoy)."""
    g = copy.deepcopy(GATEWAY)
    s = g["components"]["schemas"]
    for f in ("quota", "available"):                  # A-04: hoy hay abonos sin cupo (null)
        s["Pass"]["properties"][f]["nullable"] = True
    s["Ticket"]["required"].remove("event_date")      # A-15: event_date aún no se copia
    # A-06: aún no existe la colección rentals; las operaciones de alquiler devuelven el Space
    rutas = g["paths"]
    rutas[RUTA_ALQUILER_HOY] = {"post": copy.deepcopy(rutas["/admin/rentals/{rental_id}/resolution"]["post"])}
    for method, path in OPERACIONES_ALQUILER:
        for r in rutas[path][method]["responses"].values():
            js = r.get("content", {}).get("application/json")
            if js and "Rental" in str(js["schema"]):
                js["schema"] = {"type": "array", "items": {"$ref": "#/components/schemas/Space"}} \
                    if js["schema"].get("type") == "array" else {"$ref": "#/components/schemas/Space"}
    return g


GATEWAY_HOY = gateway_hoy()


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from controller.controller import app
    return TestClient(app)


def _route_regex(path):
    return re.compile("^" + re.sub(r"\{[^}]+\}", r"[^/]+", path) + "$")


def _rutas(routes, prefijo=""):
    """Las rutas de la app, tambien las de los routers incluidos. En las versiones nuevas de FastAPI, include_router deja el
    router dentro de app.routes (_IncludedRouter) en vez de copiar sus rutas, asi que hay que bajar a mano."""
    for r in routes:
        if hasattr(r, "original_router"):
            yield from _rutas(r.original_router.routes, prefijo + r.include_context.prefix)
        elif getattr(r, "methods", None):
            yield prefijo + r.path, r.methods


def test_todas_las_operaciones_estan_implementadas(client):
    from controller.controller import app
    implemented = {(m.lower(), path) for path, methods in _rutas(app.routes) for m in methods}
    missing = []
    for p, item in GATEWAY["paths"].items():
        for method in item:
            if method != "parameters" and (method, PREFIX + p) not in implemented:
                missing.append(f"{method.upper()} {p}")
    assert sorted(missing) == sorted(RUTAS_PENDIENTES), (
        "Operaciones sin implementar que no son ajustes pendientes: "
        + ", ".join(sorted(set(missing) - set(RUTAS_PENDIENTES)))
        + " | Ajustes ya implementados (quitar de RUTAS_PENDIENTES): "
        + ", ".join(sorted(set(RUTAS_PENDIENTES) - set(missing))))


def check(resp, method, path):
    """Comprueba que el código está documentado y que el cuerpo cumple el esquema."""
    op = GATEWAY_HOY["paths"][path][method]
    code = str(resp.status_code)
    assert code in op["responses"], f"{method.upper()} {path}: código {code} no documentado"
    r = op["responses"][code]
    if "$ref" in r:
        r = GATEWAY_HOY["components"]["responses"][r["$ref"].split("/")[-1]]
    content = r.get("content", {}).get("application/json")
    if content:
        jsonschema.validate(resp.json(), to_jsonschema(content["schema"], GATEWAY_HOY),
                            format_checker=jsonschema.FormatChecker())
    return resp


def call(client, method, path, expected, path_params=None, **kw):
    url = PREFIX + path.format(**(path_params or {}))
    resp = client.request(method.upper(), url, **kw)
    assert resp.status_code == expected, f"{method.upper()} {url}: {resp.status_code} {resp.text[:300]}"
    return check(resp, method, path)


def test_contrato_publico(client):
    client.cookies.clear()
    call(client, "get", "/status", 200)
    events = call(client, "get", "/events", 200).json()
    call(client, "get", "/events", 200, params={"name": "bel", "date_from": "2026-01-01"})
    call(client, "get", "/events", 400, params={"date_from": "01/01/2026"})
    call(client, "get", "/events/{event_id}", 200, {"event_id": events[0]["event_id"]})
    call(client, "get", "/events/{event_id}", 404, {"event_id": "no_existe"})
    artists = call(client, "get", "/artists", 200).json()
    call(client, "get", "/artists/{artist_id}", 200, {"artist_id": artists[0]["artist_id"]})
    call(client, "get", "/artists/{artist_id}", 404, {"artist_id": "no_existe"})
    call(client, "get", "/spaces", 200)
    call(client, "get", "/spaces", 200, params={"space_type": "food truck", "max_price": 1000})
    call(client, "get", "/spaces/{space_id}", 404, {"space_id": "no_existe"})
    call(client, "get", "/merch", 200)
    call(client, "get", "/providers", 200)
    # sin sesion -> 401
    call(client, "get", "/me", 401)
    call(client, "post", "/tickets", 401, json={"pass_id": "pass1"})
    call(client, "get", "/stats", 401)
    call(client, "post", "/auth/session", 400, json={})
    call(client, "post", "/auth/demo-session", 400, json={"role": "superuser"})


def test_contrato_cliente(client):
    client.cookies.clear()
    call(client, "post", "/auth/demo-session", 200, json={"role": "client"})
    call(client, "get", "/me", 200)
    call(client, "patch", "/me", 200, json={"name": "Cliente Contrato"})
    call(client, "patch", "/me", 400, json={})
    passes = call(client, "get", "/events/{event_id}", 200, {"event_id": "event_belgium"}).json()["passes"]
    t = call(client, "post", "/tickets", 201, json={"pass_id": passes[0]["pass_id"]}).json()
    call(client, "post", "/tickets", 404, json={"pass_id": "no_existe"})
    call(client, "post", "/tickets", 400, json={})
    call(client, "get", "/me/tickets", 200)
    call(client, "post", "/tickets/{ticket_id}/cancellation", 200, {"ticket_id": t["ticket_id"]})
    call(client, "post", "/tickets/{ticket_id}/cancellation", 409, {"ticket_id": t["ticket_id"]})
    call(client, "post", "/tickets/{ticket_id}/cancellation", 404, {"ticket_id": "no_existe"})
    merch = call(client, "get", "/merch", 200).json()
    o = call(client, "post", "/orders", 201, json={"merch_id": merch[0]["merch_id"], "quantity": 2}).json()
    assert o["total"] == round(merch[0]["price"] * 2, 2)
    call(client, "post", "/orders", 400, json={"merch_id": merch[0]["merch_id"], "quantity": 0})
    call(client, "post", "/orders", 404, json={"merch_id": "no_existe", "quantity": 1})
    call(client, "get", "/me/orders", 200)
    call(client, "get", "/me/rentals", 403)
    call(client, "get", "/admin/users", 403)
    call(client, "delete", "/auth/session", 204)
    call(client, "get", "/me", 401)
    pytest.ticket_id = t["ticket_id"]


def test_contrato_proveedor(client):
    client.cookies.clear()
    call(client, "post", "/auth/demo-session", 200, json={"role": "provider"})
    free = [s for s in call(client, "get", "/spaces", 200).json() if s["status"] == "free"]
    sid = free[0]["space_id"]
    s = call(client, "post", "/spaces/{space_id}/rentals", 201, {"space_id": sid}).json()
    assert s["status"] == "requested"
    call(client, "post", "/spaces/{space_id}/rentals", 409, {"space_id": sid})
    call(client, "post", "/spaces/{space_id}/rentals", 404, {"space_id": "no_existe"})
    call(client, "get", "/me/rentals", 200)
    call(client, "post", "/tickets", 403, json={"pass_id": "pass1"})
    pytest.space_id = sid


def test_contrato_admin(client):
    client.cookies.clear()
    call(client, "post", "/auth/demo-session", 200, json={"role": "admin"})
    call(client, "get", "/admin/users", 200)
    call(client, "get", "/admin/cancellations", 200)
    tid, sid = pytest.ticket_id, pytest.space_id
    t = call(client, "post", "/admin/cancellations/{ticket_id}/resolution", 200, {"ticket_id": tid},
             json={"approve": True}).json()
    assert t["status"] == "cancelled"
    call(client, "post", "/admin/cancellations/{ticket_id}/resolution", 409, {"ticket_id": tid},
         json={"approve": True})
    call(client, "post", "/admin/cancellations/{ticket_id}/resolution", 404, {"ticket_id": "no_existe"},
         json={"approve": True})
    call(client, "post", "/admin/cancellations/{ticket_id}/resolution", 400, {"ticket_id": tid}, json={})
    call(client, "get", "/admin/rentals", 200)
    s = call(client, "post", RUTA_ALQUILER_HOY, 200, {"space_id": sid},
             json={"approve": True}).json()
    assert s["status"] == "rented"
    call(client, "post", RUTA_ALQUILER_HOY, 409, {"space_id": sid}, json={"approve": False})
    call(client, "post", RUTA_ALQUILER_HOY, 404, {"space_id": "no_existe"},
         json={"approve": True})
    stats = call(client, "get", "/stats", 200).json()
    assert stats["spaces"]["by_status"]["rented"] >= 1


def test_docs_y_visor(client):
    spec = client.get("/openapi.json").json()
    assert spec["info"]["x-component"] == "C8"
    assert client.get("/docs").status_code == 200
    assert client.get("/api-docs").status_code == 200
    assert client.get("/api-docs/c5-entradas").status_code == 200
    assert client.get("/openapi/c1-usuarios.yaml").status_code == 200
    assert client.get("/openapi/nada.yaml").status_code == 404
