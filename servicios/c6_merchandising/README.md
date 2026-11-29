# C6 · Merchandising

Microservicio C6 de Subsonic Festival, generado desde `subsonic/openapi/c6-merchandising.yaml`
con `servicios/generar.py` (Python + FastAPI). Puerto **8006**.

```
python servicios/arrancar.py c6     # http://localhost:8006/docs
python servicios/probar.py c6
```

| Carpeta | Qué contiene | ¿Se edita? |
|---|---|---|
| `src/c6_merchandising/apis/` | Rutas generadas desde el YAML (capa controlador) | No: se regenera |
| `src/c6_merchandising/models/` | Modelos Pydantic generados (hacen de DTO) | No: se regenera |
| `src/c6_merchandising/impl/` | Lógica de negocio: una subclase por cada `Base*Api` de `apis/` | Sí |
| `src/c6_merchandising/dao/` | Acceso a datos: interfaces DAO, memoria y Abstract Factory | Sí |
| `tests/test_logica_*.py` | Nuestras pruebas | Sí |

Mientras una clase `Base*Api` no tenga subclase en `impl/`, sus operaciones
responden `500 Operación todavía no implementada`.
