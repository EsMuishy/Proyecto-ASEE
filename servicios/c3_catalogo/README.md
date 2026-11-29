# C3 · Catalogo

Microservicio C3 de Subsonic Festival, generado desde `subsonic/openapi/c3-catalogo.yaml`
con `servicios/generar.py` (Python + FastAPI). Puerto **8003**.

```
python servicios/arrancar.py c3     # http://localhost:8003/docs
python servicios/probar.py c3
```

| Carpeta | Qué contiene | ¿Se edita? |
|---|---|---|
| `src/c3_catalogo/apis/` | Rutas generadas desde el YAML (capa controlador) | No: se regenera |
| `src/c3_catalogo/models/` | Modelos Pydantic generados (hacen de DTO) | No: se regenera |
| `src/c3_catalogo/impl/` | Lógica de negocio: una subclase por cada `Base*Api` de `apis/` | Sí |
| `src/c3_catalogo/dao/` | Acceso a datos: interfaces DAO, memoria y Abstract Factory | Sí |
| `tests/test_logica_*.py` | Nuestras pruebas | Sí |

Mientras una clase `Base*Api` no tenga subclase en `impl/`, sus operaciones
responden `500 Operación todavía no implementada`.
