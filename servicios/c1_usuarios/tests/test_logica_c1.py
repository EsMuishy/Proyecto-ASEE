"""Pruebas de la logica de negocio de C1 (las nuestras; las test_*_api.py las genera el generador)."""
from c1_usuarios.dao.factory import get_factory
from c1_usuarios.impl.comun import crear_token


def como(user_id, role):
    return {"Authorization": f"Bearer {crear_token(user_id, role)}"}


CLIENTE = como("demo_client", "client")
PROVEEDOR = como("demo_provider", "provider")
ADMIN = como("demo_admin", "admin")


def ultimo_evento():
    return get_factory().getOutboxDAO().get_events()[-1]


def test_sesion_demo_y_token_no_valido(client):
    r = client.post("/api/v1/auth/session", json={"id_token": "demo-provider"})
    assert r.status_code == 200
    assert r.json()["user_id"] == "demo_provider" and r.json()["role"] == "provider"
    assert r.json()["new_user"] is False
    r = client.post("/api/v1/auth/session", json={"id_token": "falso"})
    assert r.status_code == 401 and r.json()["code"] == "UNAUTHENTICATED"


def test_verify_bearer_devuelve_identidad(client):
    r = client.post("/api/v1/auth/verify", json={"id_token": "demo-admin"})
    assert r.json() == {"user_id": "demo_admin", "role": "admin", "name": "Admin Demo", "email": "admin@subsonic.test"}


def test_perfil_exige_contexto(client):
    assert client.get("/api/v1/users/me").status_code == 401
    r = client.get("/api/v1/users/me", headers=CLIENTE)
    assert r.status_code == 200 and r.json()["email"] == "client@subsonic.test"


def test_actualizar_perfil(client):
    assert client.patch("/api/v1/users/me", json={}, headers=CLIENTE).status_code == 400
    r = client.patch("/api/v1/users/me", json={"service_type": "comida"}, headers=CLIENTE)
    assert r.status_code == 400
    version = client.get("/api/v1/users/me", headers=CLIENTE).json()["version"]
    r = client.patch("/api/v1/users/me", json={"address": "Avenida 1"}, headers=CLIENTE)
    assert r.json()["address"] == "Avenida 1" and r.json()["version"] == version + 1
    r = client.patch("/api/v1/users/me", json={"service_description": "Pizzas"}, headers=PROVEEDOR)
    assert r.status_code == 200 and r.json()["service_description"] == "Pizzas"


def test_consentimiento_publica_ev16(client):
    client.patch("/api/v1/users/me", json={"recommendations_opt_in": True}, headers=CLIENTE)
    ev = ultimo_evento()
    assert ev["type"] == "PreferenciasPrivacidadCambiadas"
    assert ev["data"] == {"user_id": "demo_client", "recommendations_opt_in": True}


def test_metodos_de_pago(client):
    assert client.get("/api/v1/users/me/payment-methods", headers=PROVEEDOR).status_code == 403
    malo = client.post("/api/v1/users/me/payment-methods", json={"type": "card", "provider_token": "4242424242424242"},
                       headers=CLIENTE)
    assert malo.status_code == 400
    r = client.post("/api/v1/users/me/payment-methods",
                    json={"type": "card", "provider_token": "tok_mastercard_5555", "set_default": True}, headers=CLIENTE)
    assert r.status_code == 201
    nuevo = r.json()
    assert nuevo["brand"] == "mastercard" and nuevo["last4"] == "5555" and nuevo["is_default"] is True
    metodos = client.get("/api/v1/users/me/payment-methods", headers=CLIENTE).json()
    assert [m["is_default"] for m in metodos] == [False, True]
    r = client.patch("/api/v1/users/me/payment-methods/pm_demo_visa", json={"is_default": True}, headers=CLIENTE)
    assert r.json()["is_default"] is True
    assert client.delete(f"/api/v1/users/me/payment-methods/{nuevo['payment_method_id']}", headers=CLIENTE).status_code == 204
    assert client.delete("/api/v1/users/me/payment-methods/no_existe", headers=CLIENTE).status_code == 404


def test_proveedores_publicos_sin_datos_privados(client):
    r = client.get("/api/v1/providers?service_type=merchandising")
    assert r.status_code == 200
    assert r.json() == [{"user_id": "prov_vinilos", "name": "Vinilos del Bajo", "service_type": "merchandising",
                         "service_description": "Tienda de vinilos y coleccionables de música electrónica.",
                         "photo_url": None}]
    assert all("email" not in p for p in client.get("/api/v1/providers").json())


def test_administracion_de_usuarios(client):
    assert client.get("/api/v1/users", headers=CLIENTE).status_code == 403
    proveedores = client.get("/api/v1/users?role=provider", headers=ADMIN).json()
    assert {u["user_id"] for u in proveedores} == {"demo_provider", "prov_burger", "prov_vinilos"}
    assert [u["user_id"] for u in client.get("/api/v1/users?q=burger", headers=ADMIN).json()] == ["prov_burger"]
    assert client.get("/api/v1/users/no_existe", headers=ADMIN).status_code == 404


def test_cambio_de_rol_publica_ev02(client):
    r = client.patch("/api/v1/users/prov_burger/role", json={"role": "client"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["role"] == "client"
    ev = ultimo_evento()
    assert ev["type"] == "RolCambiado" and ev["aggregate_version"] == r.json()["version"]
    assert ev["data"] == {"user_id": "prov_burger", "old_role": "provider", "new_role": "client"}
    r = client.patch("/api/v1/users/demo_admin/role", json={"role": "client"}, headers=ADMIN)
    assert r.status_code == 409


def test_foto(client):
    assert client.delete("/api/v1/users/me/photo", headers=CLIENTE).status_code == 204
    assert client.get("/api/v1/users/me", headers=CLIENTE).json()["photo_url"] is None


PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def test_subir_foto_valida_tipo_y_tamano(client):
    r = client.put("/api/v1/users/me/photo", files={"file": ("yo.png", PNG, "image/png")}, headers=PROVEEDOR)
    assert r.status_code == 200 and r.json()["photo_url"].startswith("data:image/png;base64,")
    # El tipo se mira en el contenido: un texto con nombre .jpg no vale
    r = client.put("/api/v1/users/me/photo", files={"file": ("yo.jpg", b"hola", "image/jpeg")}, headers=PROVEEDOR)
    assert r.status_code == 400
    grande = b"\xff\xd8\xff" + b"\x00" * (2 * 1024 * 1024)
    r = client.put("/api/v1/users/me/photo", files={"file": ("yo.jpg", grande, "image/jpeg")}, headers=PROVEEDOR)
    assert r.status_code == 400
    assert client.delete("/api/v1/users/me/photo", headers=PROVEEDOR).status_code == 204
    assert client.get("/api/v1/users/me", headers=PROVEEDOR).json()["photo_url"] is None


def test_alta_automatica_fija_el_claim(client, monkeypatch):
    from c1_usuarios.dao.memory import memory_store as store
    monkeypatch.setitem(store.TOKENS_DEMO, "token-nuevo", {"uid": "uid_nuevo", "email": "nuevo@test.es", "name": "Nuevo"})
    r = client.post("/api/v1/auth/session", json={"id_token": "token-nuevo"})
    assert r.status_code == 200 and r.json()["new_user"] is True and r.json()["role"] == "client"
    assert store.CLAIMS["uid_nuevo"] == "client"
    ev = ultimo_evento()
    assert ev["type"] == "UsuarioRegistrado" and ev["aggregate_id"] == "uid_nuevo" and ev["aggregate_version"] == 1
    # La segunda vez ya existe: ni se duplica ni se repite EV-01
    total = len(get_factory().getOutboxDAO().get_events())
    assert client.post("/api/v1/auth/session", json={"id_token": "token-nuevo"}).json()["new_user"] is False
    assert len(get_factory().getOutboxDAO().get_events()) == total


def test_cambio_de_rol_reintenta_el_claim_si_auth_no_responde(client, monkeypatch):
    from c1_usuarios.dao.memory import memory_store as store
    monkeypatch.setattr(store, "AUTH_DISPONIBLE", False)
    r = client.patch("/api/v1/users/prov_vinilos/role", json={"role": "client"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["role"] == "client"   # el rol ya esta guardado
    assert "prov_vinilos" not in store.CLAIMS
    assert [u.user_id for u in get_factory().getUserDAO().get_claims_pending()] == ["prov_vinilos"]
    monkeypatch.setattr(store, "AUTH_DISPONIBLE", True)
    client.post("/api/v1/auth/session", json={"id_token": "demo-admin"})   # cualquier inicio de sesion reintenta
    assert store.CLAIMS["prov_vinilos"] == "client" and "prov_vinilos" in store.REVOCADOS
    assert get_factory().getUserDAO().get_claims_pending() == []
