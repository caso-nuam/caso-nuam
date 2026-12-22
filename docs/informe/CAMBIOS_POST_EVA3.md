# Cambios posteriores a la EVA 3

Registro de las funcionalidades terminadas después de la EVA 3 y de las secciones del informe (Word) y de la
presentación que cambian con cada una. El texto de cada sección está listo para pegar. Solo se registra lo
comprobado; lo demás va marcado «pendiente».

La numeración de las secciones (§6.x, §9, §10) es la del informe de la EVA 3. Confírmala en el Word antes de
pegar.

---

## 21-12-2026 · NUAM-68 · Copia del log de auditoría en MongoDB Atlas

| Dato | Valor |
|---|---|
| Fecha | 21-12-2026 |
| Informe Word | Aplicado en la copia `Informe_EVA3_NUAM.2.1_atlas.docx` (§6.8, §6.12, §6.13, §6.14, §8.2, §9.1, §10 y §11). Las páginas finales se confirman al abrirla en Word |
| Clave | [NUAM-68](https://maurovaldiviac.atlassian.net/browse/NUAM-68) «Activar la copia del log en MongoDB Atlas desde AWS» (In Progress), creada el 21-12-2026. Se relaciona con [NUAM-16](https://maurovaldiviac.atlassian.net/browse/NUAM-16) y [NUAM-20](https://maurovaldiviac.atlassian.net/browse/NUAM-20), que cubrieron el código del outbox |
| Funcionalidad | Copia del log de auditoría fuera del servidor de la aplicación, en MongoDB Atlas, sin que una falla de esa copia afecte a NUAM |
| PR de código | Ninguno nuevo: el outbox y `sync_audit` ya están en `main` |
| Commit desplegado | `ff0527c` (el código ya está; falta configurarlo en el servidor) |
| Migraciones | No |
| Pruebas automatizadas | Sin cambios. `core/tests/test_auditoria.py` ya cubre la entrega con el UUID, el reintento sin duplicar, el fallo de red que deja el evento pendiente y el rechazo de `update`/`delete` masivos y del SQL directo en PostgreSQL |
| Configuración en Atlas | Hecha por el equipo en la consola de Atlas el 21-12-2026. El agente no la comprobó desde el servidor (pendiente, ver «Pasos pendientes en el servidor») |
| Defectos | Ninguno nuevo ni cerrado |

Comprobado en el código de `main` (`ff0527c`): `core/audit.py` (`registrar`, `deliver_event` con `_id` = UUID y
`$setOnInsert`, `sync_pending`), `core/management/commands/sync_audit.py` (opción `--limit`, 500 por omisión),
`core/servicios.py` (alta, modificación y eliminación dentro de `transaction.atomic()` junto con su evento),
`core/carga_csv.py` (carga dentro de `transaction.atomic()`), `core/access.py` (acceso denegado) y
`config/settings.py` (`MONGODB_URI`, y `MONGODB_DB` = `nuam` y `MONGODB_AUDIT_COLLECTION` = `auditoria` por
omisión).

### Secciones que cambian

#### Base de datos y auditoría (numeración por confirmar en el Word)

> **Copia del log de auditoría en MongoDB Atlas**
>
> **Objetivo.** Mantener una copia del log de auditoría fuera del servidor de la aplicación, sin que una falla de
> esa copia afecte a NUAM. PostgreSQL sigue siendo la fuente oficial del log; MongoDB Atlas guarda una réplica de
> solo agregado.
>
> **Diseño.**
>
> - Cada alta, modificación, eliminación y carga guarda su evento en `core_auditevent` dentro de la misma
>   transacción que el cambio de negocio: si la transacción falla, no queda ni el cambio ni el evento. Los
>   accesos denegados también quedan registrados en la misma tabla.
> - La tabla funciona como *outbox*: un evento sin `delivered_at` está pendiente de copiarse.
> - El comando `python manage.py sync_audit` envía los pendientes a Atlas. Usa el UUID del evento como `_id` y
>   `$setOnInsert`, de modo que reintentar no duplica. Si Atlas no responde, el evento queda pendiente para el
>   siguiente intento.
> - La conexión se configura solo con variables de entorno: `MONGODB_URI`, `MONGODB_DB` y
>   `MONGODB_AUDIT_COLLECTION`. Sin `MONGODB_URI`, NUAM funciona igual y los eventos se acumulan como pendientes.
>
> **Configuración en Atlas (historia NUAM-68, 21-12-2026).**
>
> | Elemento | Configuración | Motivo |
> |---|---|---|
> | Clúster | `nuam-auditoria`, plan M0 (gratuito), AWS, región N. Virginia (us-east-1), sin datos de ejemplo | Misma región que la EC2 de NUAM |
> | Conexión | `mongodb+srv://` con TLS | Tráfico cifrado entre la EC2 y Atlas |
> | Usuario de base de datos | `nuam_auditoria`, autenticación SCRAM, privilegio `readWrite` solo sobre la base `nuam`, restringido al clúster `nuam-auditoria`, permanente | Mínimo privilegio: no administra el proyecto ni accede a otras bases o clústeres |
> | Usuario administrador creado automáticamente por Atlas | Se eliminó, porque su contraseña quedó visible en una captura durante la configuración | No dejar credenciales expuestas y con privilegios de administrador |
> | Acceso de red (IP Access List) | Solo `52.202.230.74/32`, la IP elástica de la EC2 de NUAM; sin `0.0.0.0/0` | Solo el servidor de NUAM puede conectarse |
> | Credenciales | La cadena de conexión va únicamente en el `.env` del servidor; no se guarda en el repositorio ni en documentos | Protección de secretos |
>
> **Qué pasa si falla una de las bases.**
>
> - Si cae Atlas, NUAM sigue funcionando: los eventos quedan pendientes en PostgreSQL y se envían sin duplicar
>   cuando Atlas vuelve.
> - Si cae PostgreSQL, no se pierde lo confirmado (cada cambio y su evento se guardan en una sola transacción) y
>   se restaura el respaldo (`pg_dump`).
> - En producción se recomienda RDS Multi-AZ para PostgreSQL y un clúster de Atlas con respaldo (el plan M0 no
>   lo incluye).
>
> | Ítem | Estado |
> |---|---|
> | Código del outbox y comando `sync_audit` | Implementado |
> | Clúster, usuario y acceso de red en Atlas | Configurado (21-12-2026) |
> | Variables en el `.env` de la EC2 | Pendiente |
> | Prueba de envío y verificación en Atlas | Pendiente |
> | Envío automático cada minuto | Pendiente |

#### §10 Trabajo futuro

Agregar:

> - Configurar en la EC2 las variables de MongoDB Atlas, enviar los eventos pendientes con `sync_audit` y
>   programar el envío automático cada minuto con un temporizador de systemd.

### Pasos pendientes en el servidor

1. Agregar al `.env` de la EC2 `MONGODB_URI`, `MONGODB_DB=nuam` y `MONGODB_AUDIT_COLLECTION=auditoria`, con
   respaldo previo del archivo.
2. Probar con `sync_audit --limit 5` y luego enviar todos los pendientes; verificar en Atlas (base `nuam`,
   colección `auditoria`) que llegaron, y en `core_auditevent` que no quedan eventos sin `delivered_at`.
3. Programar el envío automático cada minuto con un temporizador de systemd (`nuam-sync-audit.timer`).
4. Comprobar que la EC2 del Learner Lab permite la salida al puerto 27017. Si no la permite, se declara como
   limitación del entorno y la copia se demuestra en local.

### Pendiente en esta entrada

- Todo lo de «Pasos pendientes en el servidor». Cuando se haga, cambiar «Pendiente» por la fecha en la tabla de
  estado, y agregar la cantidad de eventos enviados y una captura de la colección en Atlas como evidencia.
- La configuración de Atlas la informó el equipo; el agente no tiene acceso a la consola de Atlas para
  comprobarla.

---

## 20-12-2026 · NUAM-62 · Paginador de 15 filas en la grilla de calificaciones

| Dato | Valor |
|---|---|
| Fecha | 20-12-2026 |
| Clave | [NUAM-62](https://maurovaldiviac.atlassian.net/browse/NUAM-62) (In Review) |
| Funcionalidad | La grilla del mantenedor muestra 15 filas por página, con un paginador arriba y abajo de la tabla que conserva los filtros, y un orden estable |
| PR de código | [#16](https://github.com/caso-nuam/caso-nuam/pull/16), abierto y sin integrar (head `ee00369`) |
| Commit desplegado | Pendiente (PR sin integrar) |
| Fecha de despliegue | Pendiente |
| Migraciones | No |
| Pruebas automatizadas (commit `ee00369`) | SQLite: 146 ejecutadas, 145 OK, 1 saltada (el disparador del log, solo PostgreSQL), 0 fallidas. PostgreSQL 18 local: 146 ejecutadas, 146 OK, 0 saltadas, 0 fallidas. `ruff check .` sin observaciones. Antes de NUAM-62: 128 ejecutadas, 127 OK, 1 saltada. PostgreSQL 16 de producción: pendiente |
| Matriz de pruebas | 28 → 34 casos; 26 → 29 aprobados; 1 → 2 parciales; 1 → 3 pendientes; 0 fallidos |
| Defectos | Ninguno nuevo ni cerrado |
| Evidencia | `pruebas/evidencia/NUAM-62-paginador-*.png` (6 capturas) y `PS-07-bloqueo-local.png` |

### Secciones que cambian

#### §6.x Pantallas: mantenedor de calificaciones

Agregar después de la descripción de la grilla:

> La grilla muestra 15 calificaciones por página. Arriba y abajo de la tabla hay un paginador con «Anterior»,
> «Página X de Y», el total de registros y «Siguiente». Los dos paginadores tienen los mismos enlaces y
> conservan los filtros. Si el resultado cabe en una página, solo se muestra «N registros encontrados». Una
> página inválida (`?page=abc`) lleva a la primera y una mayor que el total (`?page=999`) a la última, sin
> errores. El orden es estable: ejercicio descendente, instrumento, fecha de pago, secuencia e identificador,
> de modo que ninguna fila se repite ni se pierde entre páginas. Cada paginador tiene su propia etiqueta para
> los lectores de pantalla y no usa scripts ni estilos inline (CSP).

Figuras sugeridas (en `pruebas/evidencia/`):

- `NUAM-62-paginador-page999.png`: «Página 2 de 2 · 20 registros encontrados», con el paginador arriba y abajo.
- `NUAM-62-paginador-filtro-conservado.png`: página 2 con el filtro Origen = Local conservado.
- `NUAM-62-paginador-filtro-una-pagina.png`: resultado de una sola página («4 registros encontrados»).

#### §9 Matriz de pruebas y cifras

Agregar a la matriz:

| ID | Tipo | Caso | Estado | Evidencia |
|---|---|---|---|---|
| PF-13 | Funcional | Página inválida o fuera de rango (`?page=abc`, `?page=999`) | Aprobado | NUAM-62-paginador-pageabc.png, NUAM-62-paginador-page999.png |
| PF-14 | Funcional | Filtros conservados al cambiar de página | Aprobado | NUAM-62-paginador-filtro-pagina1.png, NUAM-62-paginador-filtro-conservado.png |
| PF-15 | Funcional | Resultado de una sola página | Aprobado | NUAM-62-paginador-filtro-una-pagina.png |
| PF-16 | Funcional | Paginador de arriba y de abajo llevan a la misma página | Pendiente | — |
| PS-09 | Seguridad | Aislamiento por corredor con la grilla paginada | Parcial | NUAM-62-paginador-aislamiento-corredor-b.png |
| PA-03 | Accesibilidad | Paginador con teclado y lector de pantalla | Pendiente | — |

Agregar a PS-07 (sin cambiar el resultado del 09-12-2026):

> Reprueba local del 20-12-2026: tras 5 intentos de fuerza bruta, la pantalla de ingreso mostró «Acceso
> bloqueado temporalmente por demasiados intentos fallidos.» y el aviso de 5 intentos y 15 minutos
> (`PS-07-bloqueo-local.png`). Pendiente: cuenta usada, código HTTP 429 y si la clave correcta siguió bloqueada.

Reemplazar el resumen:

| Tipo | Casos | Aprobados | Parciales | Pendientes | Fallidos |
|---|---|---|---|---|---|
| Funcionales | 16 | 15 | 0 | 1 | 0 |
| Integración | 1 | 1 | 0 | 0 | 0 |
| Seguridad | 9 | 8 | 1 | 0 | 0 |
| Rendimiento | 2 | 2 | 0 | 0 | 0 |
| Respaldo | 1 | 1 | 0 | 0 | 0 |
| Compatibilidad | 1 | 0 | 1 | 0 | 0 |
| Usabilidad | 1 | 0 | 0 | 1 | 0 |
| Automatizadas | 1 | 1 | 0 | 0 | 0 |
| Accesibilidad | 2 | 1 | 0 | 1 | 0 |
| **Total** | **34** | **29** | **2** | **3** | **0** |

Texto para las cifras:

> La matriz tiene 34 casos: 29 aprobados, 2 parciales, 3 pendientes y ninguno fallido. La suite automatizada
> tiene 146 pruebas: en SQLite, 145 aprobadas y 1 saltada (el disparador del log, que solo existe en
> PostgreSQL); en PostgreSQL 18 local, las 146 aprobadas. `ruff` no tiene observaciones. Estas cifras
> corresponden a la rama del PR #16, que aún no se integra ni se despliega.

#### §10 Trabajo futuro

Agregar:

> - Completar la verificación a mano de NUAM-62: comprobar que el paginador de arriba y el de abajo llevan a la
>   misma página (PF-16), recorrerlo con teclado y lector de pantalla (PA-03) y capturar la grilla del
>   Corredor B (PS-09).
> - Integrar el PR #16, desplegarlo en producción y correr las pruebas en PostgreSQL 16.
> - Completar la reprueba de PS-07 con la cuenta usada, el código HTTP 429 y el intento con la clave correcta.

### Pendiente en esta entrada

- Commit desplegado y fecha de despliegue (el PR #16 no está integrado).
- Pruebas en PostgreSQL 16 de producción.
- Cuenta usada en la verificación a mano del 20-12-2026 (por los botones, un perfil operador).
- PF-16, PA-03 y la captura de la grilla del Corredor B (PS-09).
- PS-07: cuenta, HTTP 429 y clave correcta en la reprueba del 20-12-2026.
