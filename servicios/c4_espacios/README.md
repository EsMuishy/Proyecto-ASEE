# C4 · Espacios

Microservicio C4 de Subsonic Festival, generado desde `subsonic/openapi/c4-espacios.yaml`
con `servicios/generar.py` (Python + FastAPI). Puerto **8004**.

```
python servicios/arrancar.py c4     # http://localhost:8004/docs
python servicios/probar.py c4
```

| Carpeta | Qué contiene | ¿Se edita? |
|---|---|---|
| `src/c4_espacios/apis/` | Rutas generadas desde el YAML (capa controlador) | No: se regenera |
| `src/c4_espacios/models/` | Modelos Pydantic generados (hacen de DTO) | No: se regenera |
| `src/c4_espacios/impl/` | Lógica de negocio: una subclase por cada `Base*Api` de `apis/` | Sí |
| `src/c4_espacios/dao/` | Acceso a datos: interfaces DAO, memoria y Abstract Factory | Sí |
| `tests/test_logica_*.py` | Nuestras pruebas | Sí |

Mientras una clase `Base*Api` no tenga subclase en `impl/`, sus operaciones
responden `500 Operación todavía no implementada`.
