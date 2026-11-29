# Subsonic Festival · C1 Usuarios (Práctica 3, ASEE)
# Imagen del microservicio. Se construye desde su carpeta:  docker build -t subsonic-c1 servicios/c1_usuarios
# La configuración (modo de datos, secreto, direcciones de los demás) llega por variables de entorno
# desde docker-compose.yml; aquí solo hay valores por defecto.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 1) Dependencias primero: esta capa se reutiliza mientras no cambie requirements.txt
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) Código: apis/ y models/ (generados desde el YAML), impl/ y dao/ (nuestros)
COPY src/ ./src/

# 3) No se ejecuta como root
RUN useradd --create-home subsonic
USER subsonic
WORKDIR /app/src

# Valores por defecto (los sobrescribe docker-compose.yml)
ENV SUBSONIC_MODE=memory \
    SUBSONIC_LLAMADAS=http \
    SUBSONIC_PUBLICADOR=1

EXPOSE 8001

# python:3.12-slim no trae curl: la comprobación de salud se hace con Python
HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/docs')"

# Dentro del contenedor escucha en 0.0.0.0; el aislamiento de C1-C7 lo da no publicar
# su puerto en docker-compose.yml (ADR-04), no la dirección.
CMD ["uvicorn", "c1_usuarios.main:app", "--host", "0.0.0.0", "--port", "8001"]
