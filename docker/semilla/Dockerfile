# Subsonic Festival · Semilla (Práctica 3, ASEE)
# Contenedor de un solo uso: carga los datos de prueba en el emulador de Firebase y termina.
# docker-compose.yml lo arranca después de "firebase" y antes de C1-C7, que esperan a que acabe bien
# (condition: service_completed_successfully). Si el volumen ya tenía datos, no escribe nada.
#
# Contexto de construcción: la carpeta servicios/ (necesita el código de los 7 microservicios).
#   docker build -f docker/semilla/Dockerfile -t subsonic-semilla servicios
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY plantilla/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Solo lo necesario: el script, la lista de microservicios y el src/ de cada uno
COPY generar.py sembrar_emulador.py ./
COPY c1_usuarios/src c1_usuarios/src
COPY c2_escaleta/src c2_escaleta/src
COPY c3_catalogo/src c3_catalogo/src
COPY c4_espacios/src c4_espacios/src
COPY c5_entradas/src c5_entradas/src
COPY c6_merchandising/src c6_merchandising/src
COPY c7_analitica/src c7_analitica/src

RUN useradd --create-home subsonic
USER subsonic

CMD ["python", "sembrar_emulador.py"]
