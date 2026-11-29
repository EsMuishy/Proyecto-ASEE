"""Datos en memoria de C8 (modo demostracion): sesiones, revocaciones y tokens demo."""

# session_id -> {session_id, user_id, role, created_at, expires_at}
SESIONES = {}
# user_id -> {user_id, occurred_at, version, expires_at}
REVOCACIONES = {}

# ID token demo que acepta el modo memoria, igual que C1 y los botones de acceso demo de Subsonic.
TOKENS_DEMO = {
    "demo-client": {"uid": "demo_client", "role": "client"},
    "demo-provider": {"uid": "demo_provider", "role": "provider"},
    "demo-admin": {"uid": "demo_admin", "role": "admin"},
}
