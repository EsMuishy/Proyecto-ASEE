# {nombre}

Microservicio {codigo} de Subsonic Festival, generado desde `subsonic/openapi/{yaml}`
con `servicios/generar.py` (Python + FastAPI). Puerto **{puerto}**.

```
python servicios/arrancar.py {cod}     # http://localhost:{puerto}/docs
python servicios/probar.py {cod}
```

| Carpeta | Qué contiene | ¿Se edita? |
|---|---|---|
| `src/{pkg}/apis/` | Rutas generadas desde el YAML (capa controlador) | No: se regenera |
| `src/{pkg}/models/` | Modelos Pydantic generados (hacen de DTO) | No: se regenera |
| `src/{pkg}/impl/` | Lógica de negocio: una subclase por cada `Base*Api` de `apis/` | Sí |
| `src/{pkg}/dao/` | Acceso a datos: interfaces DAO, memoria y Abstract Factory | Sí |
| `tests/test_logica_*.py` | Nuestras pruebas | Sí |

Mientras una clase `Base*Api` no tenga subclase en `impl/`, sus operaciones
responden `500 Operación todavía no implementada`.
