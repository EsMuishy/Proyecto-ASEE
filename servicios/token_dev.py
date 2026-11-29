"""
token_dev.py — Crea un contexto de seguridad {user_id, role} firmado, como el que
C8 propaga a los demas microservicios, para probar las operaciones con candado en /docs.

Uso (desde la raiz del repositorio):
    python servicios/token_dev.py admin                 # user_id demo_admin
    python servicios/token_dev.py client demo_client

Copia el resultado en el boton "Authorize" de /docs (bearerAuth).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "c1_usuarios", "src"))
from c1_usuarios.impl.comun import crear_token  # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Uso: python servicios/token_dev.py <client|provider|admin> [user_id]")
    rol = sys.argv[1]
    print(crear_token(sys.argv[2] if len(sys.argv) > 2 else f"demo_{rol}", rol))
