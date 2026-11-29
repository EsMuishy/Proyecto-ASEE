"""
revisar_firebase.py — Revisa que hay en la base de datos Firestore del proyecto,
SIN MODIFICAR NADA, para compararlo con lo que esperan los microservicios.

Uso (desde la raiz del repositorio, con el entorno de servicios activado):
    pip install firebase-admin
    python servicios/revisar_firebase.py

Usa la misma clave que Subsonic (subsonic/model/dao/firebase/credentials.json) o la
indicada en SUBSONIC_FIREBASE_CREDENTIALS. Solo muestra nombres de colecciones,
numero de documentos y nombres y tipos de los campos: nunca valores (ni emails ni
nombres), asi que la salida se puede compartir sin problema.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CREDENCIALES = os.environ.get("SUBSONIC_FIREBASE_CREDENTIALS") or os.path.join(
    HERE, "..", "subsonic", "model", "dao", "firebase", "credentials.json")
MAX_DOCS = 500   # documentos que se leen como maximo por coleccion


def tipo(valor):
    nombre = type(valor).__name__
    return {"str": "texto", "int": "entero", "float": "decimal", "bool": "booleano", "list": "lista",
            "dict": "objeto", "NoneType": "null", "DatetimeWithNanoseconds": "fecha-hora"}.get(nombre, nombre)


def revisar(coleccion, sangria=""):
    campos, total, subcolecciones = {}, 0, set()
    for doc in coleccion.limit(MAX_DOCS).stream():
        total += 1
        for campo, valor in (doc.to_dict() or {}).items():
            campos.setdefault(campo, {"tipos": set(), "veces": 0})
            campos[campo]["tipos"].add(tipo(valor))
            campos[campo]["veces"] += 1
        if total <= 20:
            subcolecciones.update(c.id for c in doc.reference.collections())
    mas = "+" if total == MAX_DOCS else ""
    print(f"{sangria}- {coleccion.id}: {total}{mas} documentos")
    for campo in sorted(campos):
        info = campos[campo]
        falta = "" if info["veces"] == total else f"  (solo en {info['veces']} de {total})"
        print(f"{sangria}    {campo}: {', '.join(sorted(info['tipos']))}{falta}")
    for nombre in sorted(subcolecciones):
        print(f"{sangria}    subcolección '{nombre}' (en algunos documentos):")
        primero = next(d for d in coleccion.limit(20).stream() if any(c.id == nombre for c in d.reference.collections()))
        revisar(primero.reference.collection(nombre), sangria + "      ")


def main():
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
    except ImportError:
        sys.exit("Falta firebase-admin: pip install firebase-admin")
    if not os.path.exists(CREDENCIALES):
        sys.exit(f"No encuentro la clave de servicio en {os.path.normpath(CREDENCIALES)}")
    with open(CREDENCIALES, encoding="utf-8-sig") as f:
        proyecto = json.load(f).get("project_id", "?")
    firebase_admin.initialize_app(credentials.Certificate(CREDENCIALES))
    db = firestore.client()
    print(f"Proyecto Firebase: {proyecto}\n\nColecciones de Firestore:")
    for coleccion in sorted(db.collections(), key=lambda c: c.id):
        revisar(coleccion)
    try:
        from firebase_admin import auth
        usuarios = list(auth.list_users(max_results=1000).iterate_all())
        con_rol = sum(1 for u in usuarios if (u.custom_claims or {}).get("role"))
        print(f"\nFirebase Authentication: {len(usuarios)} usuarios, {con_rol} con el claim 'role'")
    except Exception as e:   # sin permiso o sin Authentication activado
        print(f"\nFirebase Authentication: no se ha podido leer ({type(e).__name__})")


if __name__ == "__main__":
    main()
