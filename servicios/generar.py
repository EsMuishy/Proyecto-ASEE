"""
generar.py — Genera (o regenera) el esqueleto FastAPI de cada microservicio
a partir de su especificacion OpenAPI (subsonic/openapi/*.yaml).

Uso (desde la raiz del repositorio o desde servicios/):
    python servicios/generar.py              # los 8 microservicios
    python servicios/generar.py c1 c3        # solo los indicados

Requisitos: Node.js (npx) y Java. La version del generador esta fijada en
openapitools.json (7.10.0) para que los tres generemos exactamente lo mismo.
Si npx no puede descargar el generador, se puede usar el .jar directamente:
    set OPENAPI_GENERATOR_JAR=C:\\ruta\\openapi-generator-cli-7.10.0.jar   (Windows)
    export OPENAPI_GENERATOR_JAR=/ruta/openapi-generator-cli-7.10.0.jar   (Linux/Mac)

Que es generado y que es nuestro:
  - apis/, models/, main.py y tests/ los escribe el generador: NO se editan a mano,
    se regeneran. Los retoques necesarios los aplica este script (ver retocar()).
  - impl/ (logica de negocio), dao/ (acceso a datos), requirements.txt y README.md
    son nuestros: estan en el .openapi-generator-ignore de cada microservicio y el
    generador no los pisa. impl/ y requirements.txt se crean la primera vez desde
    servicios/plantilla/.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OPENAPI_DIR = os.path.join(HERE, "..", "subsonic", "openapi")
PLANTILLA = os.path.join(HERE, "plantilla")

# codigo -> (yaml, paquete python, puerto). Puertos del LEEME de los YAML.
SERVICIOS = {
    "c1": ("c1-usuarios.yaml", "c1_usuarios", 8001),
    "c2": ("c2-escaleta.yaml", "c2_escaleta", 8002),
    "c3": ("c3-catalogo.yaml", "c3_catalogo", 8003),
    "c4": ("c4-espacios.yaml", "c4_espacios", 8004),
    "c5": ("c5-entradas.yaml", "c5_entradas", 8005),
    "c6": ("c6-merchandising.yaml", "c6_merchandising", 8006),
    "c7": ("c7-analitica.yaml", "c7_analitica", 8007),
    "c8": ("c8-gateway.yaml", "c8_gateway", 8000),
}

IGNORE = """# Ficheros propios del grupo: openapi-generator NO los sobrescribe al regenerar.
requirements.txt
README.md
tests/test_*_api.py
src/{pkg}/impl/**
src/{pkg}/dao/**
"""

MARCA = "# Añadido por servicios/generar.py"


def comando_generador():
    jar = os.environ.get("OPENAPI_GENERATOR_JAR")
    if jar:
        return ["java", "-jar", jar]
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        sys.exit("No encuentro npx. Instala Node.js o define OPENAPI_GENERATOR_JAR.")
    return [npx, "--yes", "@openapitools/openapi-generator-cli"]


def _editar(fichero, funcion):
    with open(fichero, encoding="utf-8") as f:
        texto = f.read()
    nuevo = funcion(texto)
    if nuevo != texto:
        with open(fichero, "w", encoding="utf-8") as f:
            f.write(nuevo)


def retocar(pkg, pkg_dir):
    """Corrige lo que openapi-generator 7.10.0 genera mal con nuestros YAML."""

    # 1) main.py: el generador ignora la ruta base de 'servers' (/api/v1) y no
    #    sabe nada de nuestros errores ni del contexto de seguridad.
    #    Ademas las rutas fijas tienen que ir antes que las que tienen parametros: si no,
    #    GET /users/me entraria por GET /users/{user_id} (los routers van por orden alfabetico).
    def main(texto):
        if MARCA in texto:
            return texto
        routers = re.findall(r"^app\.include_router\((\w+)\)\n", texto, flags=re.M)
        texto = re.sub(r"^app\.include_router\(\w+\)\n", "", texto, flags=re.M)
        return texto + (
            f"\n{MARCA}: prefijo /api/v1, rutas fijas primero, errores y contexto de seguridad.\n"
            "from fastapi import APIRouter  # noqa: E402\n"
            f"from {pkg}.impl import configurar  # noqa: E402\n\n"
            "api = APIRouter()\n"
            f"for router in ({', '.join(routers)},):\n"
            "    api.routes.extend(router.routes)\n"
            "api.routes.sort(key=lambda ruta: ruta.path.count(\"{\"))\n"
            "app.include_router(api, prefix=\"/api/v1\")\n"
            "configurar(app)\n")
    _editar(os.path.join(pkg_dir, "main.py"), main)

    # 2) apis/*_api.py: cada ruta responde con el codigo de exito del YAML (201, 204...),
    #    no siempre 200; los valores por defecto de los enums van entre comillas
    #    (C3 'sort', C7 'granularity'); y la respuesta binaria del QR de C5 no es 'file'.
    def apis(texto):
        texto = re.sub(r'(@router\.\w+\(\n(\s+)"[^"]+",\n)(\s+responses=\{\n\s+)(\d{3}):',
                       lambda m: m.group(1) + (f"{m.group(2)}status_code={m.group(4)},\n"
                                               if m.group(4) != "200" else "") + m.group(3) + m.group(4) + ":",
                       texto)
        texto = re.sub(r"= Query\(([a-z_]+), description=", r'= Query("\1", description=', texto)
        texto = texto.replace('"model": file, ', "").replace(") -> file:", ") -> Response:")
        # Los parametros de la URL llegan como texto: con strict=True "?limit=2" no es un int.
        texto = re.sub(r"strict=True, |, strict=True", "", texto)
        # Lo mismo con los booleanos: StrictBool no acepta "?in_stock=true" (C2 only_active, C6 in_stock).
        texto = texto.replace("Annotated[Optional[StrictBool],", "Annotated[Optional[bool],")
        # Con la lista envuelta en otro Annotated, FastAPI no la reconoce como parametro
        # de lista (?ids=a&ids=b) y responde 400. Se quita el envoltorio (maxItems).
        texto = re.sub(r"Optional\[Annotated\[(List\[\w+\]), Field\([^)]*\)\]\]", r"Optional[\1]", texto)
        # Ficheros subidos (multipart, format: binary): FastAPI los entrega como UploadFile,
        # pero el generador los declara como bytes/str y la validacion los rechaza.
        texto, n = re.subn(r'(\w+): Annotated\[Union\[StrictBytes, StrictStr, Tuple\[StrictStr, StrictBytes\]\], '
                           r'Field\(description=("[^"]*")\)\] = Form\(None, description="[^"]*"\)',
                           r"\1: UploadFile = File(..., description=\2)", texto)
        if n:
            texto = texto.replace("# coding: utf-8\n", "# coding: utf-8\n\nfrom fastapi import File, UploadFile\n", 1)
        return texto
    for fichero in glob.glob(os.path.join(pkg_dir, "apis", "*_api.py")):
        _editar(fichero, apis)

    def apis_base(texto):
        if ") -> file:" not in texto:
            return texto
        texto = texto.replace(") -> file:", ") -> Response:")
        return texto.replace("# coding: utf-8\n", "# coding: utf-8\n\nfrom fastapi import Response\n", 1)
    for fichero in glob.glob(os.path.join(pkg_dir, "apis", "*_api_base.py")):
        _editar(fichero, apis_base)

    # 2b) tests/: los test_*_api.py generados son plantillas con la peticion comentada
    #     y ademas no compilan (true, enums sin comillas...). Se borran; nuestras pruebas
    #     van en tests/test_logica_*.py y el conftest.py generado si se usa.
    for fichero in glob.glob(os.path.join(pkg_dir, "..", "..", "tests", "test_*_api.py")):
        os.remove(fichero)

    # 3) security_api.py: el generador exige la cabecera en todas las operaciones con
    #    candado, tambien en las de autenticacion opcional (un visitante recibiria 401).
    #    Quien decide es la logica de negocio con requerir_rol() (impl/comun.py).
    _editar(os.path.join(pkg_dir, "security_api.py"),
            lambda t: t.replace("HTTPBearer()", "HTTPBearer(auto_error=False)"))

    # 4) models/ con oneOf (DomainEvent): FastAPI valida el cuerpo con model_validate,
    #    que en estos modelos pierde todos los datos. Se valida con from_dict.
    def oneof(texto):
        if "one_of_schemas" not in texto or MARCA in texto:
            return texto
        texto = texto.replace("field_validator\n", "field_validator, model_validator\n", 1)
        return texto.replace("    @field_validator('actual_instance')", (
            f"    {MARCA}: FastAPI valida el cuerpo con model_validate.\n"
            "    @model_validator(mode='before')\n"
            "    @classmethod\n"
            "    def _desde_json(cls, data):\n"
            "        if isinstance(data, dict) and 'actual_instance' not in data:\n"
            "            return {'actual_instance': cls.from_dict(data).actual_instance}\n"
            "        return data\n\n"
            "    @field_validator('actual_instance')"), 1)
    for fichero in glob.glob(os.path.join(pkg_dir, "models", "*.py")):
        _editar(fichero, oneof)


def copiar_plantilla(salida, pkg_dir):
    """Primera generacion: crea nuestros ficheros a partir de servicios/plantilla/."""
    impl = os.path.join(pkg_dir, "impl")
    if not os.path.exists(os.path.join(impl, "comun.py")):
        os.makedirs(impl, exist_ok=True)
        for nombre in ("__init__.py", "comun.py"):
            shutil.copy(os.path.join(PLANTILLA, "impl", nombre), os.path.join(impl, nombre))
        shutil.copy(os.path.join(PLANTILLA, "requirements.txt"), os.path.join(salida, "requirements.txt"))
        escribir_readme(salida, pkg_dir)
    copiar_conector(salida, pkg_dir)


def copiar_conector(salida, pkg_dir):
    """Conexion con Firebase (dao/firebase/) y Firestore falso para las pruebas, si no estan ya."""
    for origen, destino in ((("dao", "firebase", "firebaseConnector.py"), (pkg_dir, "dao", "firebase", "firebaseConnector.py")),
                            (("tests", "firestore_falso.py"), (salida, "tests", "firestore_falso.py"))):
        destino = os.path.join(*destino)
        if not os.path.exists(destino):
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            shutil.copy(os.path.join(PLANTILLA, *origen), destino)
    for carpeta in (os.path.join(pkg_dir, "dao"), os.path.join(pkg_dir, "dao", "firebase")):
        inicio = os.path.join(carpeta, "__init__.py")
        if not os.path.exists(inicio):
            open(inicio, "w").close()


def escribir_readme(salida, pkg_dir):
    pkg = os.path.basename(pkg_dir)
    codigo, (yaml_file, _, puerto) = next((c, v) for c, v in SERVICIOS.items() if v[1] == pkg)
    with open(os.path.join(PLANTILLA, "README.md"), encoding="utf-8") as f:
        texto = f.read()
    with open(os.path.join(salida, "README.md"), "w", encoding="utf-8") as f:
        f.write(texto.format(nombre=f"{codigo.upper()} · {pkg.split('_', 1)[1].capitalize()}", codigo=codigo.upper(),
                             cod=codigo, yaml=yaml_file, puerto=puerto, pkg=pkg))


def generar(codigo):
    yaml_file, pkg, puerto = SERVICIOS[codigo]
    salida = os.path.join(HERE, pkg)
    pkg_dir = os.path.join(salida, "src", pkg)
    os.makedirs(salida, exist_ok=True)
    # openapi-generator se salta las operaciones marcadas con x-internal: true,
    # pero son las llamadas entre microservicios (p. ej. POST /domain-events) y
    # tambien hay que implementarlas. Generamos desde una copia con la marca renombrada.
    with open(os.path.join(OPENAPI_DIR, yaml_file), encoding="utf-8") as f:
        texto = f.read().replace("x-internal: true", "x-internal-subsonic: true")
    spec = os.path.join(tempfile.gettempdir(), f"subsonic-{yaml_file}")
    with open(spec, "w", encoding="utf-8") as f:
        f.write(texto)
    cmd = comando_generador() + [
        "generate",
        "-i", spec,
        "-g", "python-fastapi",
        "-o", salida,
        "--package-name", pkg,
        "--additional-properties",
        f"fastapiImplementationPackage={pkg}.impl,serverPort={puerto}",
    ]
    print(f"== {codigo.upper()} · {yaml_file} -> servicios/{pkg} (puerto {puerto})")
    subprocess.run(cmd, check=True, cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    retocar(pkg, pkg_dir)
    copiar_plantilla(salida, pkg_dir)
    # Se escribe despues de generar: la primera vez el generador si crea
    # impl/__init__.py; a partir de ahi ya no toca nuestros ficheros.
    with open(os.path.join(salida, ".openapi-generator-ignore"), "w", encoding="utf-8") as f:
        f.write(IGNORE.format(pkg=pkg))


def main():
    codigos = [c.lower() for c in sys.argv[1:]] or list(SERVICIOS)
    for c in codigos:
        if c not in SERVICIOS:
            sys.exit(f"Microservicio desconocido: {c}. Usa {', '.join(SERVICIOS)}")
        generar(c)
    print("\nListo. Arranca uno con:  python servicios/arrancar.py c1")


if __name__ == "__main__":
    main()
