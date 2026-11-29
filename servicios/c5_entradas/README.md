# C5 · Entradas

Microservicio C5 de Subsonic Festival, generado desde `subsonic/openapi/c5-entradas.yaml`
con `servicios/generar.py` (Python + FastAPI). Puerto **8005**.

```
python servicios/arrancar.py c5     # http://localhost:8005/docs
python servicios/probar.py c5
```

| Carpeta | Qué contiene | ¿Se edita? |
|---|---|---|
| `src/c5_entradas/apis/` | Rutas generadas desde el YAML (capa controlador) | No: se regenera |
| `src/c5_entradas/models/` | Modelos Pydantic generados (hacen de DTO) | No: se regenera |
| `src/c5_entradas/impl/` | Lógica de negocio: una subclase por cada `Base*Api` de `apis/` | Sí |
| `src/c5_entradas/dao/` | Acceso a datos: interfaces DAO, memoria y Abstract Factory | Sí |
| `tests/test_logica_*.py` | Nuestras pruebas | Sí |

Mientras una clase `Base*Api` no tenga subclase en `impl/`, sus operaciones
responden `500 Operación todavía no implementada`.
