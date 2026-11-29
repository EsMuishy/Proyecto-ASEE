# dao/firebase/semilla.py
"""
Carga en el emulador de Firebase los datos de prueba del modo memoria (dao/memory/memory_store.py).

Solo se usa con el emulador de docker-compose.yml (Práctica 3), que arranca vacío: lo llama
servicios/sembrar_emulador.py desde el contenedor "semilla". Nunca contra la base de datos real.

  sembrar(conector)       Firestore: users y users/{id}/payment_methods (formato de MODELO_DATOS.md)
  sembrar_auth(conector)  Authentication: una cuenta por usuario de prueba, con el claim "role"
                          y la contraseña CLAVE_DEMO, para poder iniciar sesión de verdad

tests/test_semilla_c1.py comprueba que, una vez cargados, los DAO de Firebase devuelven lo mismo
que los de memoria.
"""
import copy

from ..memory import memory_store as datos
from .firebaseDAO import USERS

COLECCIONES = (USERS,)
CLAVE_DEMO = "subsonic-demo"     # solo existe en el emulador local


def sembrar(conector):
    """Escribe los usuarios de prueba y sus métodos de pago. Devuelve cuántos documentos ha escrito."""
    lote = conector.lote()
    n = 0
    for user_id, usuario in datos.USERS.items():
        doc = {k: v for k, v in copy.deepcopy(usuario).items() if k != "user_id"}
        lote.set(conector.coleccion(USERS).document(user_id), doc)
        n += 1
        for metodo in datos.PAYMENT_METHODS.get(user_id, []):
            ref = conector.coleccion(USERS).document(user_id).collection("payment_methods")
            lote.set(ref.document(metodo["payment_method_id"]), copy.deepcopy(metodo))
            n += 1
    lote.commit()
    return n


def sembrar_auth(conector):
    """Crea en Authentication del emulador una cuenta por usuario de prueba. Devuelve cuántas ha creado."""
    from firebase_admin import auth
    n = 0
    for user_id, usuario in datos.USERS.items():
        try:
            auth.get_user(user_id, app=conector.app)
            continue                                        # ya estaba
        except auth.UserNotFoundError:
            pass
        auth.create_user(uid=user_id, email=usuario["email"], password=CLAVE_DEMO,
                         display_name=usuario["name"], email_verified=True, app=conector.app)
        auth.set_custom_user_claims(user_id, {"role": usuario["role"]}, app=conector.app)
        n += 1
    return n
