"""
token_firebase.py — Consigue un ID token real de Firebase Authentication para probar C1 en
modo Firebase (POST /auth/session en http://localhost:8001/docs).

Uso (desde la raiz del repositorio):
    python servicios/token_firebase.py correo@ejemplo.com contraseña

El usuario tiene que existir en Firebase Authentication con correo y contraseña (se crea en la
consola: Authentication > Usuarios > Agregar usuario, o iniciando sesion en la web de PI).
Usa la apiKey de subsonic/firebase_web_config.json, la misma que la web de PI.
"""
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "..", "subsonic", "firebase_web_config.json")
URL = "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key="


def main():
    if len(sys.argv) != 3:
        sys.exit("Uso: python servicios/token_firebase.py <correo> <contraseña>")
    if not os.path.exists(CONFIG):
        sys.exit(f"No encuentro {os.path.normpath(CONFIG)} (la configuracion web de Firebase de PI)")
    with open(CONFIG, encoding="utf-8-sig") as f:
        clave = json.load(f)["apiKey"]
    cuerpo = json.dumps({"email": sys.argv[1], "password": sys.argv[2], "returnSecureToken": True}).encode()
    peticion = urllib.request.Request(URL + clave, cuerpo, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion) as respuesta:
            print(json.load(respuesta)["idToken"])
    except urllib.error.HTTPError as e:
        motivo = json.load(e).get("error", {}).get("message", e.reason)
        sys.exit(f"Firebase ha rechazado el inicio de sesion: {motivo}")


if __name__ == "__main__":
    main()
