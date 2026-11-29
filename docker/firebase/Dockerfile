# Subsonic Festival · Base de datos (Práctica 3, ASEE)
# Emulador oficial de Firebase con los tres productos que usan los microservicios:
#   Firestore (8080), Authentication (9099) y Storage (9199), más su interfaz web (4000).
# Los datos se guardan en /datos, donde docker-compose.yml monta el volumen firebase-datos:
# al arrancar se importan y al parar (docker compose stop/down) se exportan a /datos/export.
#
# firebase-tools 15 necesita Node 20+ y Java 21 (los emuladores de Firestore y Storage son .jar).
# Multi-stage: se parte de la imagen oficial de Node y se copia el Java de la imagen oficial de
# Eclipse Temurin, sin instalar paquetes con apt.
FROM eclipse-temurin:21-jre AS java

FROM node:22-slim

ARG FIREBASE_TOOLS_VERSION=15.37.0

COPY --from=java /opt/java/openjdk /opt/java/openjdk
ENV JAVA_HOME=/opt/java/openjdk \
    PATH="/opt/java/openjdk/bin:${PATH}"

RUN npm install -g firebase-tools@${FIREBASE_TOOLS_VERSION} \
 && npm cache clean --force

# Usuario sin privilegios (la imagen de node ya trae "node") y carpeta del volumen
RUN mkdir -p /datos /emulador && chown node:node /datos /emulador
USER node
WORKDIR /emulador

# Descarga en la imagen los .jar y la interfaz, para no bajarlos en cada arranque
RUN firebase setup:emulators:firestore \
 && firebase setup:emulators:storage \
 && firebase setup:emulators:ui

COPY --chown=node:node firebase.json firestore.rules storage.rules arrancar.sh ./

ENV GCLOUD_PROJECT=subsonic-local

EXPOSE 8080 9099 9199 4000

# Sano cuando Firestore y Authentication responden
HEALTHCHECK --interval=10s --timeout=5s --start-period=40s --retries=10 \
  CMD node -e "Promise.all([fetch('http://127.0.0.1:8080/'), fetch('http://127.0.0.1:9099/')]).then(r => process.exit(r.every(x => x.ok) ? 0 : 1)).catch(() => process.exit(1))"

VOLUME ["/datos"]

CMD ["sh", "arrancar.sh"]
