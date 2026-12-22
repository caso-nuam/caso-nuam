# caso-nuam · Mantenedor de calificaciones tributarias

Mantenedor web en el que cada corredor consulta las
calificaciones oficiales de la Bolsa y gestiona sus propias calificaciones locales: ingreso con cálculo de
factores a 8 decimales, modificación, eliminación, carga masiva por CSV y log de auditoría.

Equipo: Mauro Valdivia (Scrum Master, desarrollo), Polette Henríquez (Product Owner, desarrollo) y
Alejandra Campusano (desarrollo Full Stack).

Todos los datos del repositorio son ficticios.

## Tecnologías

| Componente | Versión |
|---|---|
| Python | 3.12 o superior (probado con 3.13) |
| Django | 5.2.19 |
| PostgreSQL | 16 (base de negocio) |
| MongoDB Atlas | opcional, solo para el log de auditoría |
| psycopg | 3.3.9 |
| Argon2 (argon2-cffi) | 25.1.0 |
| django-axes | 9.1.0 (bloqueo tras intentos fallidos) |

Si `POSTGRES_DB` queda vacío en `.env`, la aplicación usa SQLite local (`db.sqlite3`): solo para pruebas rápidas y
demostración. Para eso basta con dejar la línea como `POSTGRES_DB=` y omitir el paso 2.

## Instalación desde cero

1. Clonar el repositorio y crear el entorno virtual.

   ```bash
   git clone https://github.com/caso-nuam/caso-nuam.git
   cd caso-nuam
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements-dev.txt
   ```

2. Crear la base y el usuario de PostgreSQL (con `psql` como superusuario).

   ```sql
   CREATE ROLE nuam_app LOGIN PASSWORD 'cambie-esta-clave';
   CREATE DATABASE nuam OWNER nuam_app;
   ```

3. Configurar las variables de entorno.

   ```bash
   cp .env.example .env
   ```

   Completar en `.env` al menos `DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD`. Para generar una clave secreta:

   ```bash
   python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
   ```

   `.env` está en `.gitignore`: nunca se sube al repositorio.

4. Crear las tablas (incluye los grupos de perfil) y cargar los datos de prueba.

   ```bash
   python manage.py migrate
   python manage.py seed_demo --password "<clave de al menos 12 caracteres>"
   ```

5. Levantar la aplicación y entrar a http://127.0.0.1:8000/

   ```bash
   python manage.py runserver
   ```

### Recrear la base con datos de prueba

Solo en desarrollo; borra todos los datos de la base configurada:

```bash
python manage.py flush --no-input
python manage.py seed_demo --password "<clave>"
```

## Usuarios de prueba por rol

`seed_demo` crea estas cuentas con la clave que se le entregue (no queda escrita en el código):

| Usuario | Rol | Corredor | Puede |
|---|---|---|---|
| `operador_a` | Operador | Corredor A | Consultar, ingresar, modificar, eliminar y cargar CSV |
| `consultor_a` | Consultor | Corredor A | Solo consultar |
| `auditor_a` | Auditor | Corredor A | Consultar y revisar el log de auditoría |
| `operador_b` | Operador | Corredor B | Lo mismo que `operador_a`, solo en su corredor |
| `auditor_b` | Auditor | Corredor B | Revisar el log del Corredor B, incluidos sus intentos de acceso denegado |
| `admin_tecnico` | Administrador técnico | — | Solo `/admin/`: crear y editar cuentas, asignar rol (grupo) y corredor, y gestionar corredores. No borra cuentas (se desactivan), no puede darse superusuario y no ve calificaciones ni el log. Ve y levanta los bloqueos por intentos fallidos (Axes › Access attempts) |

También crea una calificación oficial (`INSTR-A`) con los factores del ejemplo del HDU.

**Bloqueo por intentos fallidos.** Tras 5 intentos fallidos con la misma cuenta desde la misma IP, el acceso
queda bloqueado 15 minutos (se ajusta con `NUAM_LOGIN_INTENTOS` y `NUAM_LOGIN_BLOQUEO_MINUTOS`). Para
desbloquear antes: `admin_tecnico` borra el registro en `/admin/axes/accessattempt/`, o en la terminal
`python manage.py axes_reset_username operador_a`.

## Funciones

- **Mantenedor** (`/calificaciones/`): filtros por mercado, origen, ejercicio e instrumento, validados en el
  servidor. La grilla muestra los factores 8 a 37 con 8 decimales y coma; ejercicio, instrumento y secuencia
  quedan fijos y solo la tabla se desplaza. Cada corredor ve las oficiales y sus locales; si tiene un ajuste
  local del mismo evento, se muestra el local. La grilla muestra 15 filas por página, con un paginador arriba y
  abajo de la tabla que conserva los filtros; una página inválida lleva a la primera y una mayor que el total, a
  la última (NUAM-62).
- **Ingreso en 3 pasos** (`/ingreso/`): datos del evento, montos (o factores directos) y revisión de
  factores, que se pueden ajustar antes de grabar.
- **Modificar y eliminar** solo calificaciones locales propias. La llave no se modifica. La eliminación es
  lógica, con confirmación y por POST; si existía la oficial del mismo evento, vuelve a verse.
- **Carga masiva** (`/carga/`): vista previa con fila, campo y motivo de cada error. Si una fila falla, el
  lote completo se rechaza. Al confirmar se crea o actualiza según la llave única, dentro del corredor de
  la sesión y en una transacción. El CSV original se guarda con su huella SHA-256. Los errores de una carga
  se descargan en CSV (HU-09) con el mismo formato del importador.
- **Log de auditoría** (`/historial/`, rol Auditor): usuario, corredor, fecha y hora, acción, calificación,
  valor anterior y nuevo, y vía (manual o archivo). Solo inserción.

### Regla de cálculo

`factor(n) = monto(n) / suma de los montos de las columnas 8 a 19`, para n = 8…37, con `Decimal` y
redondeo `ROUND_HALF_UP` a 8 decimales (`core/calculo.py`). Se rechaza: divisor cero, montos negativos o no
numéricos, factores con más de 8 decimales o mayores que 1, y suma de factores 8 a 19 mayor que 1. Los
valores nunca se ajustan en silencio.

### Formato del CSV

- UTF-8 (con o sin BOM), separador `;`, fechas `DD-MM-AAAA`.
- Decimales con coma (`0,52277431`, `48,50`). El punto solo se acepta como separador de miles en grupos de tres
  (`192.770.580`); un número como `0.5` o `192.77` se rechaza con un mensaje que pide usar coma. La misma regla
  rige en el ingreso manual.
- Encabezado obligatorio y en este orden:

  ```
  tipo_carga;ejercicio;mercado;instrumento;fecha_pago;secuencia;numero_dividendo;valor_historico;descripcion;c8;…;c37
  ```

- `tipo_carga`: `MONTOS` (calcula los factores) o `FACTORES` (los recibe directamente).
- Mercado `ACN`, `CFI` o `FM`. Secuencia mayor a 10.000.
- Los textos no pueden comenzar con `=`, `+`, `-` o `@` (protección contra fórmulas).
- Límites configurables: `NUAM_CSV_MAX_BYTES` (2 MB) y `NUAM_CSV_MAX_FILAS` (5000).
- Archivo de ejemplo descargable en la pantalla de carga.

Archivos de prueba en `pruebas/`:

| Archivo | Contenido |
|---|---|
| `carga_masiva_prueba_nuam.csv` | 33 filas con errores intencionales; el lote se rechaza e informa 14 filas con error |
| `carga_valida_nuam.csv` | 19 filas válidas del archivo anterior; se usa para la carga y la recarga sin duplicados |

## Pruebas

```bash
python manage.py test core      # 146 pruebas (en SQLite se salta 1: el disparador del log)
ruff check .                    # estilo y reglas de seguridad
```

Las pruebas corren en SQLite por defecto o en PostgreSQL si `.env` define `POSTGRES_DB`.

| Archivo | Cubre |
|---|---|
| `test_calculo.py` | PT-01 a PT-03: ejemplo del HDU, divisor cero y límites |
| `test_acceso.py` | PT-06 (ID ajeno → 404), PT-07 (roles) y prioridad local |
| `test_ingreso_y_modelo.py` | Ingreso, duplicado y restricciones de la base |
| `test_mantenedor_y_edicion.py` | Casos de la clase 11 y casos 1 a 3 de la clase 12 |
| `test_carga_csv.py` | Casos 4 a 6 de la clase 12, PT-04, PT-05 y PT-08 |
| `test_auditoria.py` | Entrega idempotente del log a MongoDB |
| `test_admin_tecnico.py` | Gestión de cuentas por el administrador técnico, sin escalamiento ni acceso de negocio |
| `test_reporte_errores.py` | HU-09: descarga de errores de carga, aislamiento por corredor y celdas seguras |
| `test_bloqueo_login.py` | Bloqueo tras 5 intentos fallidos por cuenta e IP, duración de 15 minutos y desbloqueo |
| `test_accesibilidad.py` | NUAM-43: etiquetas, salto al contenido, foco visible, errores enlazados al campo y contraste AA |
| `test_paginacion.py` | NUAM-62: 15 filas por página, paginador arriba y abajo, filtros conservados, páginas inválidas, orden estable y aislamiento por corredor |
| `test_correo_recuperacion.py` | NUAM-69: correo de recuperación en HTML con texto alternativo y UTF-8, código real de 8 dígitos y 2 minutos, nombre escapado, saludo neutro e invalidación del código si el envío falla |

### Matriz de pruebas de la EVA 3

La matriz con resultado esperado, resultado obtenido y evidencia está en
[`pruebas/MATRIZ_PRUEBAS.md`](pruebas/MATRIZ_PRUEBAS.md): 34 casos funcionales, de integración, seguridad,
rendimiento, respaldo, compatibilidad, usabilidad y accesibilidad, con una captura por caso en `pruebas/evidencia/`. Los
defectos y su severidad están en [`pruebas/DEFECTOS.md`](pruebas/DEFECTOS.md). El modelo de datos (tablas,
llave única, índices y tipos exactos) está en [`docs/BASE_DE_DATOS.md`](docs/BASE_DE_DATOS.md).

| Script | Para qué |
|---|---|
| `pruebas/ejecutar_matriz.py` | Ejecuta en el navegador los casos funcionales, de integración y de seguridad y guarda la evidencia |
| `pruebas/rendimiento.py` | PT-11: carga de un CSV de 1.000 filas y consulta con 20 usuarios concurrentes |
| `pruebas/poblar_volumen.py` | Completa 10.000 calificaciones ficticias para la prueba de consulta (solo bases de prueba) |
| `pruebas/respaldo_restauracion.sh` | PT-09: respaldo, restauración en una base aislada y comparación |
| `pruebas/accesibilidad.py` | PA-02: auditoría WCAG 2.1 AA con axe-core (`npm install axe-core@4`) y recorrido con teclado |

## Log de auditoría en MongoDB Atlas (opcional)

Cada cambio guarda su evento en PostgreSQL en la misma transacción (outbox). Con `MONGODB_URI` configurada,
este comando entrega los pendientes sin duplicar (usa el UUID del evento como `_id`):

```bash
python manage.py sync_audit
```

Si Atlas no responde, los eventos quedan pendientes para el siguiente intento.

## Logs técnicos

Los errores de la aplicación se escriben en `logs/nuam.log` (rotativo), aparte del log de auditoría. Al
usuario solo se le muestran mensajes sin detalles internos.

## Producción

Con `DJANGO_DEBUG=0` se exige `DJANGO_SECRET_KEY` y se activan HTTPS, cookies seguras y HSTS. Archivos
estáticos: `python manage.py collectstatic`.

## Estructura

```
config/              configuración de Django (settings, urls)
core/
  access.py          roles, corredor de la sesión y consultas permitidas
  calculo.py         cálculo y validación de factores
  servicios.py       crear, modificar y eliminar con su log
  carga_csv.py       lectura, validación y grabado del CSV
  audit.py           outbox y entrega a MongoDB
  views.py           vistas
  templates/ static/ interfaz (guía de estilo de la maqueta Figma)
  tests/             pruebas automatizadas
pruebas/             CSV de prueba, matriz, defectos, scripts y evidencia de la EVA 3
docs/                guion de la demostración
```
