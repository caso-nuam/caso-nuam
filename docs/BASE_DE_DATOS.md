# Base de datos · NUAM

Base de negocio en **PostgreSQL 16** (SQLite solo para pruebas rápidas). Log de auditoría también en
PostgreSQL (outbox) y entregado a **MongoDB Atlas** con `python manage.py sync_audit`.
Estructura obtenida con `\d` en PostgreSQL tras aplicar las migraciones 0001 a 0007.

## Tablas y relaciones

| Tabla | Qué guarda | Relaciones |
|---|---|---|
| `core_broker` | Corredores (código único, nombre, activo) | 1:N con usuarios, calificaciones, cargas y log |
| `core_user` | Usuarios (Django, contraseña con Argon2) y su corredor | N:1 con corredor; N:M con grupos (roles) |
| `core_qualification` | Calificación: llave del evento, origen (OFICIAL/LOCAL), vía (MANUAL/ARCHIVO/SISTEMA), vigente | N:1 con corredor (nulo en las oficiales); 1:N con factores |
| `core_factor` | Un factor por columna 8 a 37: posición, monto y valor | N:1 con calificación |
| `core_auditevent` | Log de auditoría y outbox: quién, cuándo, acción (INGRESO, MODIFICACIÓN, ELIMINACIÓN, CARGA o DENEGADO), registro, vía, cambios (antes y después) | N:1 con usuario y corredor |
| `axes_accessattempt`, `axes_accesslog` | Intentos de inicio de sesión y bloqueos (django-axes): 5 fallos por cuenta e IP bloquean 15 minutos | Las crea django-axes; la migración 0007 da al administrador técnico permiso para verlos y levantar un bloqueo |
| `core_passwordrecoverycode` | Códigos de recuperación de contraseña (NUAM-63, migración 0008): el código guardado solo como hash (`make_password`, Argon2), creación, vencimiento (2 minutos), intentos (máximo 5), fecha de uso y la IP que lo pidió. Un código usado, vencido o con 5 intentos queda marcado como usado | N:1 con usuario (se borra con el usuario) |
| `core_cargaarchivo` | Cada carga CSV: archivo original, huella SHA-256, estado, conteos y errores por fila | N:1 con usuario y corredor |

## Llave única de una calificación

Ejercicio + mercado + instrumento + fecha de pago + secuencia + número de dividendo, más el corredor en las
locales. Son dos índices únicos parciales, solo sobre registros vigentes:

```sql
clave_unica_local   UNIQUE (broker_id, fiscal_year, market, instrument, payment_date, sequence, dividend_number)
                    WHERE active AND origin = 'LOCAL'
clave_unica_oficial UNIQUE (fiscal_year, market, instrument, payment_date, sequence, dividend_number)
                    WHERE active AND origin = 'OFICIAL'
```

Así el mismo evento puede tener un ajuste local en cada corredor sin chocar con la oficial; la recarga de un
CSV actualiza en vez de duplicar, y una eliminación lógica libera la llave.

## Índices y restricciones

| Tabla | Índice o restricción | Para qué |
|---|---|---|
| `core_qualification` | `idx_corredor_ejercicio (broker_id, fiscal_year)` | Consulta del mantenedor por corredor y ejercicio |
| `core_qualification` | `origen_corredor_coherente` (CHECK) | Una oficial no tiene corredor; una local sí |
| `core_factor` | `factor_unico_por_columna UNIQUE (qualification_id, position)` | Un solo factor por columna |
| `core_factor` | `columna_8_a_37` y `factor_entre_0_y_1` (CHECK) | Columnas válidas y factores entre 0 y 1 también en la base |
| `core_auditevent` | `event_id UNIQUE` | UUID para entregar a MongoDB sin duplicar |
| `core_auditevent` | Disparador `core_auditevent_solo_insercion` | Rechaza UPDATE (salvo la marca de entrega) y DELETE, incluso por SQL directo |
| `core_passwordrecoverycode` | `core_passwo_user_id_f284b5_idx (user_id, expires_at)` | Buscar los códigos vigentes de un usuario |
| Todas | Índices de cada llave foránea | Uniones y filtros por corredor y usuario |

## Tipos exactos

| Campo | Tipo | Por qué |
|---|---|---|
| `core_factor.value` | `NUMERIC(12,8)` | Factor con 8 decimales exactos; nunca `float` (los binarios no representan 0,1 exacto) |
| `core_factor.amount` | `NUMERIC(24,8)` | Monto exacto con que se calculó el factor: hasta 16 dígitos enteros; la pantalla admite 2 decimales |
| `historical_value` | `NUMERIC(18,2)` | Valor monetario |
| `update_factor` | `NUMERIC(12,8)` | Factor con 8 decimales |

El cálculo usa `decimal.Decimal` con `ROUND_HALF_UP` (`core/calculo.py`), y la base guarda el mismo valor.

## Datos no estructurados

| Dato | Dónde | Por qué ahí |
|---|---|---|
| CSV original | `core_cargaarchivo.contenido` (`bytea`) con su `sha256` | Evidencia de cada carga con acceso restringido: no se publica como archivo estático y la confirmación vuelve a validar el mismo contenido |
| Errores por fila de una carga | `core_cargaarchivo.errores` (`jsonb`) | Lista variable de fila, campo y motivo |
| Detalle del log (valor anterior y nuevo) | `core_auditevent.changes` (`jsonb`) | Estructura variable según la acción; queda en la misma transacción que el cambio |
| Copia del log fuera de la base de negocio | MongoDB Atlas, colección `auditoria`, `_id` = UUID del evento | Repositorio no relacional e independiente; la entrega es idempotente y reintentable |

## Normalización

- **1FN:** cada factor es una fila de `core_factor` (no 30 columnas repetidas ni listas en un campo).
- **2FN y 3FN:** los datos del corredor viven solo en `core_broker` y se referencian por llave foránea; los
  factores dependen solo de su calificación y su columna; el usuario y su rol están en tablas propias.
- **Excepción deliberada:** el log guarda una copia de los valores en `changes` (`jsonb`), porque debe
  conservar cómo estaba el registro en ese momento aunque después cambie.
