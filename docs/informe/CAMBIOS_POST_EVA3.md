# Cambios posteriores a la EVA 3

Registro de las funcionalidades terminadas después de la EVA 3 y de las secciones del informe (Word) y de la
presentación que cambian con cada una. El texto de cada sección está listo para pegar. Solo se registra lo
comprobado; lo demás va marcado «pendiente».

La numeración de las secciones (§6.x, §9, §10) es la del informe de la EVA 3. Confírmala en el Word antes de
pegar.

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
