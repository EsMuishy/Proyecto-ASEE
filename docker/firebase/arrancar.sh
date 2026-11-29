#!/bin/sh
# Arranca los emuladores. Si el volumen ya tiene datos de una ejecución anterior, los importa.
# Los datos van en /datos/export y no en /datos directamente: al exportar, el emulador borra y vuelve
# a crear la carpeta, y /datos es el punto de montaje del volumen (no se puede borrar).
# "exec" para que el emulador sea el proceso 1 y reciba el SIGTERM de "docker compose stop/down":
# así exporta los datos al volumen antes de salir.
set -e
DATOS=/datos/export
if [ -f "$DATOS/firebase-export-metadata.json" ]; then
  IMPORTAR="--import=$DATOS"
  echo "Importando los datos guardados en el volumen ($DATOS)"
else
  IMPORTAR=""
  echo "Volumen vacío: el emulador arranca sin datos (los carga el contenedor semilla)"
fi
exec firebase emulators:start --project "${GCLOUD_PROJECT}" ${IMPORTAR} --export-on-exit="$DATOS"
