# C2 · Escaleta

Microservicio C2 de Subsonic Festival, generado desde `subsonic/openapi/c2-escaleta.yaml`
con `servicios/generar.py` (Python + FastAPI). Puerto **8002**.

```
python servicios/arrancar.py c2     # http://localhost:8002/docs
python servicios/probar.py c2
```

| Carpeta | Qué contiene | ¿Se edita? |
|---|---|---|
| `src/c2_escaleta/apis/` | Rutas generadas desde el YAML (capa controlador) | No: se regenera |
| `src/c2_escaleta/models/` | Modelos Pydantic generados (hacen de DTO) | No: se regenera |
| `src/c2_escaleta/impl/` | Lógica de negocio: una subclase por cada `Base*Api` de `apis/` | Sí |
| `src/c2_escaleta/dao/` | Acceso a datos: interfaces DAO, memoria y Abstract Factory | Sí |
| `tests/test_logica_*.py` | Nuestras pruebas | Sí |

Mientras una clase `Base*Api` no tenga subclase en `impl/`, sus operaciones
responden `500 Operación todavía no implementada`.
