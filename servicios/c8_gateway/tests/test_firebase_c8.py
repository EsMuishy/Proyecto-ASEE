"""Pruebas de los DAO de Firebase de C8 con el Firestore falso (sin red ni clave de servicio)."""
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi.testclient import TestClient

from c8_gateway.dao.factory import set_factory
from c8_gateway.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c8_gateway.dao.interfaceAuthDAO import InterfaceAuthDAO, TokenNoValido
from c8_gateway.impl import llamadas
from c8_gateway.impl.comun import crear_token
from c8_gateway.main import app as aplicacion
from firestore_falso import ConectorFalso

PUBLICADOR = {"Authorization": f"Bearer {crear_token('publicador', 'publicador')}"}


class AuthFalso(InterfaceAuthDAO):
    """Hace de Firebase Authentication: token -> (uid, claim role, iat)."""

    def __init__(self):
        self.tokens = {}

    def verify_id_token(self, id_token):
        if id_token not in self.tokens:
            raise TokenNoValido("token malo")
        return dict(self.tokens[id_token])

    def firebase_disponible(self):
        return True


class FactoriaPrueba(FirebaseDAOFactory):
    def __init__(self, conector, auth):
        super().__init__(conector)
        self.auth = auth

    def getAuthDAO(self):
        return self.auth


class Red:
    def __init__(self):
        self.peticiones, self.respuestas = [], {}

    def __call__(self, peticion):
        self.peticiones.append(peticion)
        estado, cuerpo = self.respuestas.get((peticion.method, peticion.url.path), (204, None))
        return httpx.Response(estado, json=cuerpo) if cuerpo is not None else httpx.Response(estado)


@pytest.fixture
def entorno():
    conector, auth, red = ConectorFalso(), AuthFalso(), Red()
    factoria = FactoriaPrueba(conector, auth)
    set_factory(factoria)
    llamadas.set_cliente(httpx.Client(transport=httpx.MockTransport(red)))
    yield factoria, conector.db.datos, auth, red
    set_factory(None)
    llamadas.set_cliente(None)


def ahora():
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------ DAO de sesiones

def test_sesiones_en_firestore(entorno):
    factoria, db, _, _ = entorno
    dao = factoria.getSessionDAO()
    s = dao.create_session("u1", "client")
    assert len(s["session_id"]) >= 43
    doc = db[f"user_sessions/{s['session_id']}"]
    assert doc["user_id"] == "u1" and doc["role"] == "client" and doc["expires_at"] - doc["created_at"] == timedelta(hours=1)
    assert dao.get_session(s["session_id"])["role"] == "client"
    assert dao.get_session("no_existe") is None
    dao.delete_session(s["session_id"])
    dao.delete_session(s["session_id"])                                   # no falla si ya no esta
    assert f"user_sessions/{s['session_id']}" not in db


def test_una_sesion_caducada_se_borra_al_leerla(entorno):
    factoria, db, _, _ = entorno
    dao = factoria.getSessionDAO()
    s = dao.create_session("u1", "client")
    db[f"user_sessions/{s['session_id']}"]["expires_at"] = ahora() - timedelta(seconds=1)
    assert dao.get_session(s["session_id"]) is None
    assert f"user_sessions/{s['session_id']}" not in db


def test_borrar_las_sesiones_de_un_usuario(entorno):
    factoria, db, _, _ = entorno
    dao = factoria.getSessionDAO()
    a, b, otra = dao.create_session("u1", "client"), dao.create_session("u1", "client"), dao.create_session("u2", "admin")
    assert dao.delete_user_sessions("u1") == 2
    assert dao.get_session(a["session_id"]) is None and dao.get_session(b["session_id"]) is None
    assert dao.get_session(otra["session_id"]) is not None
    assert dao.delete_user_sessions("u1") == 0


# ------------------------------------------------------------------ DAO de revocaciones

def test_revocaciones_solo_si_la_version_es_mayor(entorno):
    factoria, db, _, _ = entorno
    dao = factoria.getRevocationDAO()
    t1 = datetime(2026, 11, 5, 10, 0, tzinfo=timezone.utc)
    assert dao.save_revocation("u1", t1, 2) is True
    assert dao.save_revocation("u1", t1, 2) is False                     # repetido
    assert dao.save_revocation("u1", t1 - timedelta(hours=1), 1) is False  # viejo
    assert dao.get_revocation("u1")["version"] == 2
    t2 = t1 + timedelta(hours=1)
    assert dao.save_revocation("u1", t2, 3) is True
    r = dao.get_revocation("u1")
    assert (r["version"], r["occurred_at"]) == (3, t2)
    assert db["role_revocations/u1"]["expires_at"] - ahora() < timedelta(hours=1, seconds=5)
    assert dao.get_revocation("otro") is None


def test_una_revocacion_caducada_ya_no_cuenta(entorno):
    factoria, db, _, _ = entorno
    dao = factoria.getRevocationDAO()
    dao.save_revocation("u1", ahora(), 5)
    db["role_revocations/u1"]["expires_at"] = ahora() - timedelta(seconds=1)
    assert dao.get_revocation("u1") is None
    assert dao.save_revocation("u1", ahora(), 1) is True                  # se puede volver a guardar


# ------------------------------------------------------------------ Flujo completo con Firestore

def test_login_con_c1_guarda_la_sesion_en_firestore_y_ev02_la_borra(entorno):
    factoria, db, _, red = entorno
    red.respuestas[("POST", "/api/v1/auth/session")] = (200, {"user_id": "u_real", "role": "client", "email": "a@b.es",
                                                              "expires_at": "2026-11-05T11:00:00Z"})
    red.respuestas[("GET", "/api/v1/users/me")] = (200, {"user_id": "u_real"})
    c = TestClient(aplicacion)
    assert c.post("/api/v1/auth/session", json={"id_token": "tk"}).status_code == 200
    sid = c.cookies["session_id"]
    assert db[f"user_sessions/{sid}"]["user_id"] == "u_real"
    assert c.get("/api/v1/me").status_code == 200
    evento = {"event_uuid": "00000000-0000-4000-8000-000000000002", "type": "RolCambiado", "version": 1,
              "occurred_at": "2026-11-05T10:00:00Z", "source": "C1", "aggregate_id": "u_real", "aggregate_version": 2,
              "data": {"user_id": "u_real", "old_role": "client", "new_role": "admin"}}
    assert TestClient(aplicacion).post("/api/v1/domain-events", json=evento, headers=PUBLICADOR).status_code == 204
    assert f"user_sessions/{sid}" not in db and db["role_revocations/u_real"]["version"] == 2
    assert c.get("/api/v1/me").status_code == 401
    assert c.post("/api/v1/auth/demo-session", json={"role": "client"}).status_code == 404    # con Firebase no hay demo


def test_bearer_con_id_token_de_firebase(entorno):
    factoria, db, auth, red = entorno
    ahora_s = int(ahora().timestamp())
    auth.tokens["tk-client"] = {"uid": "u1", "role": "client", "iat": ahora_s}
    red.respuestas[("GET", "/api/v1/users/me")] = (200, {"user_id": "u1"})
    c = TestClient(aplicacion)
    assert c.get("/api/v1/me", headers={"Authorization": "Bearer tk-client"}).status_code == 200
    assert c.get("/api/v1/me", headers={"Authorization": "Bearer malo"}).status_code == 401
    assert c.get("/api/v1/admin/users", headers={"Authorization": "Bearer tk-client"}).status_code == 403
    # revocacion posterior a la emision del token (EV-02): 401
    factoria.getRevocationDAO().save_revocation("u1", ahora() + timedelta(seconds=30), 2)
    assert c.get("/api/v1/me", headers={"Authorization": "Bearer tk-client"}).status_code == 401
    # un token emitido despues del cambio vale
    auth.tokens["tk-nuevo"] = {"uid": "u1", "role": "provider", "iat": ahora_s + 60}
    assert c.get("/api/v1/me", headers={"Authorization": "Bearer tk-nuevo"}).status_code == 200


def test_token_sin_claim_role_se_verifica_una_vez_con_c1(entorno):
    _, _, auth, red = entorno
    auth.tokens["tk-nuevo"] = {"uid": "u_nuevo", "role": None, "iat": int(ahora().timestamp())}
    red.respuestas[("POST", "/api/v1/auth/verify")] = (200, {"user_id": "u_nuevo", "role": "client"})
    red.respuestas[("GET", "/api/v1/users/me")] = (200, {"user_id": "u_nuevo"})
    c = TestClient(aplicacion)
    assert c.get("/api/v1/me", headers={"Authorization": "Bearer tk-nuevo"}).status_code == 200
    verificacion = [p for p in red.peticiones if p.url.path == "/api/v1/auth/verify"]
    assert len(verificacion) == 1 and json.loads(verificacion[0].content) == {"id_token": "tk-nuevo"}
    red.respuestas[("POST", "/api/v1/auth/verify")] = (401, {"success": False, "code": "UNAUTHENTICATED", "error": "x"})
    assert c.get("/api/v1/me", headers={"Authorization": "Bearer tk-nuevo"}).status_code == 401


def test_status_con_firebase(entorno):
    r = TestClient(aplicacion).get("/api/v1/status")
    assert r.json()["mode"] == "firebase" and r.json()["firebase_login"] is True


def test_acceso_demo_solo_con_el_emulador(monkeypatch):
    """Practica 3: con Firebase real POST /auth/demo-session no existe; con el emulador si."""
    from c8_gateway.dao.firebase.firebaseDAO import FirebaseAuthDAO
    monkeypatch.delenv("FIRESTORE_EMULATOR_HOST", raising=False)
    assert FirebaseAuthDAO(ConectorFalso()).acceso_demo() is False
    monkeypatch.setenv("FIRESTORE_EMULATOR_HOST", "firebase:8080")
    assert FirebaseAuthDAO(ConectorFalso()).acceso_demo() is True
