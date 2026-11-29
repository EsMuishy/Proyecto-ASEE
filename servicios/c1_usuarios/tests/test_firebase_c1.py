"""Pruebas de los DAO de Firebase de C1 con el Firestore falso (sin red ni clave de servicio)."""
import pytest

from c1_usuarios.dao.factory import set_factory
from c1_usuarios.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c1_usuarios.dao.memory.memoryDAO import MemoryAuthDAO, MemoryPhotoDAO
from c1_usuarios.impl.comun import crear_token
from firestore_falso import ConectorFalso


class FactoriaDePrueba(FirebaseDAOFactory):
    """Firestore falso; Authentication y Storage simulados como en el modo demo."""

    def getAuthDAO(self):
        return MemoryAuthDAO()

    def getPhotoDAO(self):
        return MemoryPhotoDAO()


@pytest.fixture
def db():
    conector = ConectorFalso()
    # Usuario tal y como lo guardaba PI: "" en los campos vacios y sin los campos nuevos
    conector.coleccion("users").document("uid_pi").set({
        "user_id": "uid_pi", "email": "pi@test.es", "name": "Usuario PI", "address": "",
        "role": "provider", "service_type": "", "service_description": ""})
    set_factory(FactoriaDePrueba(conector))
    yield conector.db.datos
    set_factory(None)


def como(user_id, role):
    return {"Authorization": f"Bearer {crear_token(user_id, role)}"}


def outbox(datos):
    return [v for k, v in datos.items() if k.startswith("outbox_c1/")]


def test_lee_usuarios_de_pi(client, db):
    r = client.get("/api/v1/users/me", headers=como("uid_pi", "provider"))
    assert r.status_code == 200
    assert r.json()["service_type"] is None and r.json()["address"] is None and r.json()["version"] == 1


def test_alta_guarda_usuario_y_ev01_juntos(client, db):
    r = client.post("/api/v1/auth/session", json={"id_token": "demo-client"})
    assert r.status_code == 200 and r.json()["new_user"] is True
    assert db["users/demo_client"]["role"] == "client" and db["users/demo_client"]["version"] == 1
    [ev] = outbox(db)
    assert ev["type"] == "UsuarioRegistrado" and ev["aggregate_id"] == "demo_client"


def test_perfil_incrementa_version_y_publica_ev16(client, db):
    yo = como("uid_pi", "provider")
    r = client.patch("/api/v1/users/me", json={"recommendations_opt_in": True, "service_type": "bebida"}, headers=yo)
    assert r.status_code == 200 and r.json()["version"] == 2
    assert db["users/uid_pi"]["service_type"] == "bebida" and db["users/uid_pi"]["version"] == 2
    [ev] = outbox(db)
    assert ev["type"] == "PreferenciasPrivacidadCambiadas" and ev["aggregate_version"] == 2
    client.patch("/api/v1/users/me", json={"name": "Otro"}, headers=yo)
    assert len(outbox(db)) == 1   # sin cambio de consentimiento no hay EV-16


def test_cambio_de_rol(client, db):
    r = client.patch("/api/v1/users/uid_pi/role", json={"role": "admin"}, headers=como("admin_x", "admin"))
    assert r.status_code == 200 and db["users/uid_pi"]["role"] == "admin"
    [ev] = outbox(db)
    assert ev["data"] == {"user_id": "uid_pi", "old_role": "provider", "new_role": "admin"}


def test_metodos_de_pago_en_subcoleccion(client, db):
    client.post("/api/v1/auth/session", json={"id_token": "demo-client"})
    yo = como("demo_client", "client")
    a = client.post("/api/v1/users/me/payment-methods", json={"type": "card", "provider_token": "tok_visa_1111"},
                    headers=yo).json()
    b = client.post("/api/v1/users/me/payment-methods",
                    json={"type": "card", "provider_token": "tok_amex_2222", "set_default": True}, headers=yo).json()
    assert db[f"users/demo_client/payment_methods/{a['payment_method_id']}"]["is_default"] is False
    assert db[f"users/demo_client/payment_methods/{b['payment_method_id']}"]["is_default"] is True
    client.delete(f"/api/v1/users/me/payment-methods/{b['payment_method_id']}", headers=yo)
    assert f"users/demo_client/payment_methods/{b['payment_method_id']}" not in db
    assert len(client.get("/api/v1/users/me/payment-methods", headers=yo).json()) == 1


def test_foto(client, db):
    yo = como("uid_pi", "provider")
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
    r = client.put("/api/v1/users/me/photo", files={"file": ("a.png", png, "image/png")}, headers=yo)
    assert r.status_code == 200 and db["users/uid_pi"]["photo_url"].startswith("data:image/png")
    client.delete("/api/v1/users/me/photo", headers=yo)
    assert db["users/uid_pi"]["photo_url"] is None
