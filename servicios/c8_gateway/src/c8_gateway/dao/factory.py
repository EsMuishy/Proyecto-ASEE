"""
Elige la factoria de DAOs segun SUBSONIC_MODE:
  memory   (por defecto) datos de prueba en memoria, sin Firebase
  firebase Firestore + Firebase Authentication + Storage, con la clave de servicio de PI
"""
import os

_factory = None


def get_factory():
    global _factory
    if _factory is None:
        modo = os.environ.get("SUBSONIC_MODE", "memory").strip().lower()
        if modo == "firebase":
            from .firebase.firebaseDAOFactory import FirebaseDAOFactory
            _factory = FirebaseDAOFactory()
        elif modo == "memory":
            from .memory.memoryDAOFactory import MemoryDAOFactory
            _factory = MemoryDAOFactory()
        else:
            raise ValueError(f"SUBSONIC_MODE={modo!r}: usa memory o firebase")
    return _factory


def set_factory(factoria):
    """Para las pruebas: usa esta factoria (None vuelve a elegirla segun SUBSONIC_MODE)."""
    global _factory
    _factory = factoria
