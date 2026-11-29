"""
Datos de prueba de C1 en memoria (modo demo). Son los mismos usuarios que el modo
demo de Subsonic (subsonic/model/dao/memory/memory_store.py), con los campos de
c1-usuarios.yaml.
"""

_ALTA = "2026-09-01T10:00:00+00:00"


def _usuario(user_id, email, name, role, address=None, service_type=None, service_description=None):
    return {"user_id": user_id, "email": email, "name": name, "address": address, "role": role,
            "photo_url": None, "service_type": service_type, "service_description": service_description,
            "recommendations_opt_in": False, "created_at": _ALTA, "version": 1}


USERS = {u["user_id"]: u for u in [
    _usuario("demo_client", "client@subsonic.test", "Cliente Demo", "client", address="Calle Falsa 123"),
    _usuario("demo_provider", "provider@subsonic.test", "Proveedor Demo", "provider", address="Polígono Sur 7",
             service_type="comida", service_description="Food truck de bocadillos y opciones vegetarianas."),
    _usuario("demo_admin", "admin@subsonic.test", "Admin Demo", "admin"),
    _usuario("prov_burger", "hola@burgersonica.test", "Burger Sónica", "provider",
             service_type="comida", service_description="Hamburguesas gourmet y opciones veganas."),
    _usuario("prov_vinilos", "info@vinilosdelbajo.test", "Vinilos del Bajo", "provider",
             service_type="merchandising",
             service_description="Tienda de vinilos y coleccionables de música electrónica."),
]}

# user_id -> lista de metodos de pago (dicts con los campos de PaymentMethod)
PAYMENT_METHODS = {
    "demo_client": [{"payment_method_id": "pm_demo_visa", "type": "card", "brand": "visa", "last4": "4242",
                     "exp_month": 12, "exp_year": 2028, "holder": "CLIENTE DEMO", "is_default": True}],
}

# outbox_c1: eventos pendientes de publicar (ADR-13).
OUTBOX = []

# Firebase Authentication simulado: tokens de los botones de acceso demo de Subsonic y
# claims 'role' fijados (user_id -> rol). AUTH_DISPONIBLE = False simula que no responde.
TOKENS_DEMO = {f"demo-{rol}": {"uid": f"demo_{rol}", "email": f"{rol}@subsonic.test", "name": f"{rol.capitalize()} Demo"}
               for rol in ("client", "provider", "admin")}
CLAIMS = {}
REVOCADOS = set()
AUTH_DISPONIBLE = True

# Firebase Storage simulado: user_id -> URL de la foto (data: URL con la imagen).
FOTOS = {}
