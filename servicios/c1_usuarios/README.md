# C1 · Usuarios

Microservicio C1 de Subsonic Festival, generado desde `subsonic/openapi/c1-usuarios.yaml`
con `servicios/generar.py` (Python + FastAPI). Puerto **8001**.

```
python servicios/arrancar.py c1     # http://localhost:8001/docs
python servicios/probar.py c1
```

| Carpeta | Qué contiene | ¿Se edita? |
|---|---|---|
| `src/c1_usuarios/apis/` | Rutas generadas desde el YAML (capa controlador) | No: se regenera |
| `src/c1_usuarios/models/` | Modelos Pydantic generados (hacen de DTO) | No: se regenera |
| `src/c1_usuarios/impl/` | Lógica de negocio: una subclase por cada `Base*Api` de `apis/` | Sí |
| `src/c1_usuarios/dao/` | Acceso a datos: interfaces DAO, memoria y Abstract Factory | Sí |
| `tests/test_logica_*.py` | Nuestras pruebas | Sí |

Mientras una clase `Base*Api` no tenga subclase en `impl/`, sus operaciones
responden `500 Operación todavía no implementada`.
