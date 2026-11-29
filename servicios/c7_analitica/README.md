# C7 · Analitica

Microservicio C7 de Subsonic Festival, generado desde `subsonic/openapi/c7-analitica.yaml`
con `servicios/generar.py` (Python + FastAPI). Puerto **8007**.

```
python servicios/arrancar.py c7     # http://localhost:8007/docs
python servicios/probar.py c7
```

| Carpeta | Qué contiene | ¿Se edita? |
|---|---|---|
| `src/c7_analitica/apis/` | Rutas generadas desde el YAML (capa controlador) | No: se regenera |
| `src/c7_analitica/models/` | Modelos Pydantic generados (hacen de DTO) | No: se regenera |
| `src/c7_analitica/impl/` | Lógica de negocio: una subclase por cada `Base*Api` de `apis/` | Sí |
| `src/c7_analitica/dao/` | Acceso a datos: interfaces DAO, memoria y Abstract Factory | Sí |
| `tests/test_logica_*.py` | Nuestras pruebas | Sí |

Mientras una clase `Base*Api` no tenga subclase en `impl/`, sus operaciones
responden `500 Operación todavía no implementada`.
