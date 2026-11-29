"""
settings.py — Configuracion centralizada de Subsonic Festival.

Todo lo "configurable" esta aqui para no tener rutas ni flags repartidos
por el codigo. Se controla con variables de entorno (o con los flags de
main.py, que simplemente rellenan estas variables).

  SUBSONIC_MODE   auto | firebase | memory      (por defecto: auto)
      auto      -> intenta Firebase; si no hay credentials.json o no hay
                   conexion a Internet, arranca en modo memoria (demo).
      firebase  -> obliga a usar Firebase (si falla, la app NO arranca).
      memory    -> datos en memoria, sin Internet ni Firebase.
  USE_MEMORY=1    alias antiguo de SUBSONIC_MODE=memory (se mantiene por compatibilidad).
  SUBSONIC_PORT   puerto del servidor (por defecto 8000).
  ALLOW_DEMO_LOGIN  1/0 -> muestra los botones "entrar como cliente/proveedor/admin"
                    (por defecto 1; ponlo a 0 si algun dia se despliega en serio).
"""
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Clave de servicio de Firebase (back-end, Admin SDK). NUNCA se sube a git.
CREDENTIALS_PATH = os.path.join(BASE_DIR, "model", "dao", "firebase", "credentials.json")

# Configuracion web de Firebase (front-end, login con Google/email). Tampoco se sube.
FIREBASE_WEB_CONFIG_PATH = os.path.join(BASE_DIR, "firebase_web_config.json")


def get_mode():
    if os.environ.get("USE_MEMORY") == "1":
        return "memory"
    mode = os.environ.get("SUBSONIC_MODE", "auto").strip().lower()
    return mode if mode in ("auto", "firebase", "memory", "microservicios") else "auto"


def get_port():
    # En modo microservicios el 8000 lo ocupa C8, asi que la web va al 8080.
    por_defecto = "8080" if get_mode() == "microservicios" else "8000"
    try:
        return int(os.environ.get("SUBSONIC_PORT", por_defecto))
    except ValueError:
        return int(por_defecto)


def get_url_c8():
    """URL base de la API de C8 (API Gateway) para el modo microservicios. 127.0.0.1 y no localhost:
    en Windows localhost prueba antes ::1 y cada conexion nueva tarda ~2 s."""
    return os.environ.get("SUBSONIC_URL_C8", "http://127.0.0.1:8000/api/v1").rstrip("/")


def allow_demo_login():
    return os.environ.get("ALLOW_DEMO_LOGIN", "1") != "0"


def load_firebase_web_config():
    """
    Devuelve el dict con la config web de Firebase o None si no esta
    configurada (fichero inexistente o apiKey vacia). Con None la pagina
    de login oculta los botones de Google/email y solo deja el acceso demo.
    """
    try:
        with open(FIREBASE_WEB_CONFIG_PATH, "r", encoding="utf-8-sig") as f:
            cfg = json.load(f)
        if cfg.get("apiKey") and cfg.get("projectId"):
            return cfg
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return None
