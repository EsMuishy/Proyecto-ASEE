# C8 · Gateway

Microservicio C8 de Subsonic Festival, generado desde `subsonic/openapi/c8-gateway.yaml`
con `servicios/generar.py` (Python + FastAPI). Puerto **8000**.

```
python servicios/arrancar.py c8     # http://localhost:8000/docs
python servicios/probar.py c8
```

| Carpeta | Qué contiene | ¿Se edita? |
|---|---|---|
| `src/c8_gateway/apis/` | Rutas generadas desde el YAML (capa controlador) | No: se regenera |
| `src/c8_gateway/models/` | Modelos Pydantic generados (hacen de DTO) | No: se regenera |
| `src/c8_gateway/impl/` | Lógica de negocio: una subclase por cada `Base*Api` de `apis/` | Sí |
| `src/c8_gateway/dao/` | Acceso a datos: interfaces DAO, memoria y Abstract Factory | Sí |
| `tests/test_logica_*.py` | Nuestras pruebas | Sí |

Mientras una clase `Base*Api` no tenga subclase en `impl/`, sus operaciones
responden `500 Operación todavía no implementada`.
