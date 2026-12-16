# Módulo: registro de cambios (auditoría)

**Fase:** 0 · **Código:** `sice/auditoria.py` · **Problema:** 9 y requisito no funcional «registro de quién hizo cada cambio»

## Qué resuelve

Saber **quién hizo qué, cuándo y desde qué PC**. Sirve para aclarar dudas («¿quién dio de baja este proyector?»), para la entrega-recepción de personal y para que el control no dependa de la memoria de una persona.

## Cómo se usa en el código

```python
from .auditoria import diferencias, registrar

antes = {"nombre": fila["nombre"], "rol": fila["rol"]}
despues = {"nombre": nuevo_nombre, "rol": nuevo_rol}
db.execute("UPDATE ...", (...))
registrar("usuario.editar", "usuarios", usuario_id, diferencias(antes, despues))
db.commit()  # el cambio y su registro se guardan juntos
```

- `registrar()` toma el usuario de la sesión (`g.usuario`) y la IP de la petición. **No hace commit.**
- `diferencias()` devuelve solo los campos que cambiaron: `{"nombre": ["Antes", "Después"]}`.
- Toda acción nueva se declara en el diccionario `ACCIONES`, con su texto para la pantalla. Una acción no declarada provoca un error, para evitar errores de escritura.

## Garantías

- La tabla tiene triggers que **impiden modificar o borrar** registros, incluso con acceso directo a la base.
- Se guarda una copia del nombre de usuario (`usuario_nombre`), así el registro se entiende aunque el usuario cambie de nombre.

## Pantalla

**Registro de cambios** (solo administrador, permiso `auditoria.ver`):
- Filtros por usuario, acción y rango de fechas.
- 50 registros por página, del más reciente al más antiguo.
- Detalle de cada cambio como «campo: antes → después».

## Pendiente

- Exportar el registro a Excel (fase 5).
- Ver el historial de un registro concreto desde su ficha (por ejemplo, la de un equipo en la fase 1).
