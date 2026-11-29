# Subsonic Festival · ASEE 2026/27

Repositorio del grupo para las prácticas de **Arquitecturas Software para Entornos Empresariales (ASEE)**,
sobre **Subsonic Festival**, una aplicación de gestión de un festival de música electrónica.

- **Práctica 1:** arquitectura en 8 componentes y su especificación OpenAPI (un YAML por componente).
- **Práctica 2:** implementación de esos 8 componentes como microservicios que se comunican entre sí,
  con persistencia en Firebase, y la aplicación web funcionando sobre ellos.

**Integrantes:** Hugo Muñoz Romero, Gledson Marcus Marciano de Araujo Junior y Francisco Javier Borox González.

## Componentes

Cada microservicio está hecho con **Python + FastAPI**, generado desde su YAML con openapi-generator, y guarda
sus datos en memoria (datos de prueba) o en **Firestore**.

| Componente | Código | Especificación | Puerto |
|---|---|---|---|
| C1 Usuarios | [`servicios/c1_usuarios`](servicios/c1_usuarios) | [`c1-usuarios.yaml`](subsonic/openapi/c1-usuarios.yaml) | 8001 |
| C2 Escaleta | [`servicios/c2_escaleta`](servicios/c2_escaleta) | [`c2-escaleta.yaml`](subsonic/openapi/c2-escaleta.yaml) | 8002 |
| C3 Catálogo | [`servicios/c3_catalogo`](servicios/c3_catalogo) | [`c3-catalogo.yaml`](subsonic/openapi/c3-catalogo.yaml) | 8003 |
| C4 Espacios | [`servicios/c4_espacios`](servicios/c4_espacios) | [`c4-espacios.yaml`](subsonic/openapi/c4-espacios.yaml) | 8004 |
| C5 Entradas | [`servicios/c5_entradas`](servicios/c5_entradas) | [`c5-entradas.yaml`](subsonic/openapi/c5-entradas.yaml) | 8005 |
| C6 Merchandising | [`servicios/c6_merchandising`](servicios/c6_merchandising) | [`c6-merchandising.yaml`](subsonic/openapi/c6-merchandising.yaml) | 8006 |
| C7 Analítica | [`servicios/c7_analitica`](servicios/c7_analitica) | [`c7-analitica.yaml`](subsonic/openapi/c7-analitica.yaml) | 8007 |
| C8 Gateway (puerta de entrada) | [`servicios/c8_gateway`](servicios/c8_gateway) | [`c8-gateway.yaml`](subsonic/openapi/c8-gateway.yaml) | 8000 |
| Aplicación web | [`subsonic`](subsonic) | Usa la API de C8 | 8080 |

Todas las rutas van bajo `/api/v1`, y cada microservicio publica su documentación interactiva en
`http://127.0.0.1:<puerto>/docs`.

## Estructura del repositorio

```
servicios/          los 8 microservicios, las pruebas de extremo a extremo (e2e/) y los scripts
  cN_nombre/          cada microservicio: apis/ y models/ generados desde el YAML,
                      impl/ con la lógica de negocio y dao/ con la persistencia (memoria y Firestore)
  arrancar.py         arranca uno, varios o los 8 microservicios
  probar.py           pasa las pruebas
  generar.py          regenera un microservicio desde su YAML sin perder la lógica
subsonic/           la aplicación web (MVC + DAO + Abstract Factory) y los YAML de la Práctica 1 (openapi/)
```

## Cómo arrancarlo

Hacen falta **Python 3.10 o superior** y dos entornos virtuales, uno para los microservicios y otro para la
web, porque usan versiones distintas de FastAPI. Los comandos son para Windows; en Linux o macOS se activa
con `source .../bin/activate`.

**1. Los 8 microservicios** (desde la raíz del repositorio, en una terminal):

```
python -m venv servicios\.venv
servicios\.venv\Scripts\activate
pip install -r servicios\requirements.txt
python servicios\arrancar.py todos
```

**2. La web sobre los microservicios** (en otra terminal):

```
python -m venv subsonic\venv
subsonic\venv\Scripts\activate
pip install -r subsonic\requirements.txt
python subsonic\main.py --microservicios
```

Después se abre **http://127.0.0.1:8080**. En **Entrar** hay un acceso de prueba como cliente, proveedor o
administrador, sin contraseña.

Por defecto se usan los datos de prueba en memoria, que se pierden al parar. Para usar la base de datos real
se añade `--firebase` a `arrancar.py`. Hacen falta la clave de servicio de Firebase, que no está en el
repositorio, y un secreto propio en la variable `SUBSONIC_CONTEXT_SECRET` para firmar el contexto de seguridad
(ver [`servicios/README.md`](servicios/README.md#secreto-del-contexto-de-seguridad)).

Solo C8 (puerto 8000) queda abierto a la red; C1–C7 escuchan únicamente en `127.0.0.1`.

## Pruebas

```
python servicios\probar.py todo        # las de cada microservicio y las de extremo a extremo (arranca los 8)
cd subsonic && python -m pytest tests  # las de la web y del contrato OpenAPI
```

## Más documentación

- [`servicios/README.md`](servicios/README.md): arquitectura de cada microservicio, cómo se regeneran desde los
  YAML, comunicación entre ellos (llamadas HTTP y eventos de dominio) y pruebas de extremo a extremo.
- [`servicios/MODELO_DATOS.md`](servicios/MODELO_DATOS.md): colecciones de Firestore de cada microservicio.
- [`subsonic/README.md`](subsonic/README.md): la aplicación web en detalle.
- [`subsonic/openapi/LEEME.md`](subsonic/openapi/LEEME.md): las especificaciones OpenAPI de la Práctica 1.
