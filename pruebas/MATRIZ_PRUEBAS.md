# Matriz de pruebas · EVA 3 (clase 13)

Resultado esperado contra resultado obtenido, con evidencia. Los casos conservan los identificadores del
plan de la U2 (PT-01 a PT-11) y de las clases 11 y 12. Prefijos de tipo: **PF** funcional, **PI** integración,
**PS** seguridad, **PR** rendimiento, **PU** usabilidad, **PA** automatizada y accesibilidad. PA-02 se ejecutó el
09-12-2026 sobre la rama `feature/accesibilidad` con `pruebas/accesibilidad.py` (axe-core 4, SQLite), y PF-12
sobre `feature/reporte-errores-carga`. Los casos PF-13 a PF-16, PS-09 y PA-03 (NUAM-62, paginador de la grilla)
se verificaron a mano el 20-12-2026 en local (`http://127.0.0.1:8000`, PostgreSQL 18), sobre la rama
`feature/NUAM-62-paginador` (commit `ee00369`, PR #16 sin integrar). Datos de esa sesión: 20 registros visibles
sin filtro (19 locales del corredor y 1 oficial, `INSTR-A`). La cuenta usada no se informó (pendiente); por los
botones «Ingresar» y «Carga masiva», es un perfil operador.

## Protocolo de ejecución

1. **Preparar.** Base PostgreSQL 16 recreada (`nuam_eva3`), `migrate` y `seed_demo`. Código de `main`
   (commit `72c95c4`), el mismo para todos.
2. **Ejecutar.** Cada caso en orden con `pruebas/ejecutar_matriz.py`, que sigue los pasos en el navegador
   (Chromium, 1366 × 900) sin improvisar. Rendimiento con `pruebas/rendimiento.py`; respaldo con
   `pruebas/respaldo_restauracion.sh`.
3. **Registrar.** El resultado obtenido es el texto que mostró la aplicación (`evidencia/resultados.json`) y
   una captura por caso en `evidencia/`.
4. **Comparar.** Aprobado si coincide con lo esperado; si no, fallido.
5. **Reportar.** Cada caso fallido o hallazgo abre un defecto en `DEFECTOS.md`.

**Entorno de la ejecución del 01-12-2026, 23:04–23:07:** servidor de desarrollo de Django
(`runserver`, `DJANGO_DEBUG=1`) y PostgreSQL 16 en el mismo equipo (2 vCPU, 7 GB de RAM), sin red de por
medio. Los tiempos de rendimiento corresponden a ese entorno.

**Quién prueba.** Esta ejecución la hizo un script del repositorio. La clase 13 pide que quien programó una
función no la pruebe: una integrante distinta debe repetir los casos (con el script o a mano) y completar la
columna «Ejecutó» antes de la EVA 3.

## Matriz

| ID | Tipo | Caso | Resultado esperado | Resultado obtenido | Estado | Evidencia | Ejecutó |
|---|---|---|---|---|---|---|---|
| PF-01 | Funcional | Ingreso del ejemplo del HDU (PT-01 · C11-1) | F8 = 0,52277431; F9 = 0,17400052; F11 = 0,30322517; F25 = 0,19335488; F30 = 0,04294924; suma 8 a 19 = 1,00000000; graba y abre el detalle | Mostró esos cinco factores y la suma 1,00000000; al grabar abrió el detalle con «Calificación grabada y registrada en el log de auditoría» | Aprobado | PF-01a.png, PF-01b.png | Script |
| PF-02 | Funcional | Factores directos con suma 1,10 (PT-03 · C11-2) | No graba e informa la suma 1,10000000 | Permaneció en el formulario con «La suma de los factores 8 a 19 es 1,10000000 y no puede superar 1» | Aprobado | PF-02.png | Script |
| PF-03 | Funcional | Secuencia 9.999 (C11-3) | No graba y marca el campo secuencia | El navegador no envió el formulario y marcó el campo («Value must be greater than or equal to 10001»; el idioma es el del navegador). La validación del servidor se prueba en PS-06 | Aprobado | PF-03.png | Script |
| PF-04 | Funcional | Alta duplicada con la misma llave (PT-08 · C11-4) | Rechazo con mensaje claro, sin duplicar | «Ya existe una calificación local con la misma llave para su corredor» | Aprobado | PF-04.png | Script |
| PF-05 | Funcional | Montos solo fuera de 8 a 19: divisor cero (PT-02) | Bloquea el cálculo y no graba | «La suma de los montos de las columnas 8 a 19 es cero: no se pueden calcular factores» | Aprobado | PF-05.png | Script |
| PF-06 | Funcional | Monto con punto decimal (192770580.50) | Rechazo que pide usar coma | «Monto col. 8: «192770580.50» usa punto. Los decimales se escriben con coma…» | Aprobado | PF-06.png | Script |
| PF-07 | Funcional | Modificar el monto de la columna 9 (C12-1) | Recalcula F9 = 128.323.756 ÷ 432.907.196 = 0,29642325; actualiza la hora; el log guarda antes y después | F9 pasó a 0,29642325. El log registró el evento a las 23:04:50 con F9 0.17400052 → 0.29642325 y M9 64161878.00 → 128323756.00. El detalle muestra la hora sin segundos (D-03) | Aprobado | PF-07a.png, PF-07b.png | Script |
| PF-08 | Funcional | Eliminar una calificación local propia (C12-3) | Pide confirmación, elimina por POST, deja de verse y queda en el log | Pidió confirmación; al confirmar: «Calificación QA-BORRAR (secuencia 10005) eliminada. Queda en el log de auditoría»; ya no aparece en la grilla | Aprobado | PF-08a.png, PF-08b.png | Script |
| PF-09 | Funcional | CSV válido de 3 filas (C12-4 · PT-04) | 3 calificaciones creadas con vía «Archivo» | «Carga confirmada: 3 calificaciones creadas y 0 actualizadas con vía «Archivo»»; la grilla muestra 3 con vía Archivo | Aprobado | PF-09a.png, PF-09b.png | Script |
| PF-10 | Funcional | CSV de prueba con errores (C12-5 · PT-05) | Vista previa con fila, campo y motivo; no graba nada | 19 válidas, 14 con error, estado «Rechazada»; tabla de 14 errores; sin botón de grabar; «No se grabó ninguna fila» | Aprobado | PF-10.png | Script |
| PF-11 | Funcional | Recargar el mismo CSV de 3 filas (C12-6 · PT-04) | Actualiza sin duplicar | Vista previa con 3 «Actualizar»; «0 calificaciones creadas y 3 actualizadas» | Aprobado | PF-11.png | Script |
| PF-12 | Funcional | Descargar el reporte de errores de una carga rechazada (HU-09 · NUAM-13) | CSV con fila, campo y motivo de cada error, igual a la pantalla | «Descargar errores (CSV)» entregó `carga-1-errores.csv`: UTF-8 con BOM, separador punto y coma, encabezado y 14 errores iguales a la tabla. Otro corredor recibe 404 y queda «Acceso denegado» en el log | Aprobado | PF-12.png, PF-12-errores.csv | Script |
| PF-13 | Funcional | Grilla de 15 filas por página: número de página inválido o fuera de rango (NUAM-62) | `?page=abc` muestra la página 1; `?page=999` muestra la última, con «Anterior» y sin «Siguiente»; ninguna da error | 20-12-2026: `?page=abc` mostró «Página 1 de 2 · 20 registros encontrados», con «Siguiente» y sin «Anterior». `?page=999` mostró «Página 2 de 2 · 20 registros encontrados», 5 filas (20 − 5 = 15 en la página 1), «Anterior» y sin «Siguiente», con el paginador arriba y abajo. Ninguna dio error. La captura de la página 1 está cortada: no se ven las 15 filas. `?page=0` y `?page=-1` solo se comprobaron en las pruebas automatizadas | Aprobado | NUAM-62-paginador-pageabc.png, NUAM-62-paginador-page999.png | A mano |
| PF-14 | Funcional | Los filtros se conservan al cambiar de página (NUAM-62) | Con Origen = Local, la página 2 mantiene el filtro en la URL y en el formulario | 20-12-2026: con Origen = Local, «Página 1 de 2 · 19 registros encontrados» y «Siguiente». La página 2 (`?mercado=&origen=LOCAL&ejercicio=&instrumento=&page=2`) mostró «Página 2 de 2 · 19 registros encontrados», 4 filas, el filtro en la URL y en el formulario, y el paginador arriba y abajo | Aprobado | NUAM-62-paginador-filtro-pagina1.png, NUAM-62-paginador-filtro-conservado.png | A mano |
| PF-15 | Funcional | Resultado de una sola página (NUAM-62) | Con 15 registros o menos no hay «Anterior», «Siguiente», «Página X de Y» ni paginador abajo; el total aparece una sola vez, arriba | 20-12-2026: con Mercado = CFI y Origen = Local, «4 registros encontrados» una sola vez, arriba, y 4 filas. Sin «Anterior», «Siguiente», «Página X de Y» ni paginador abajo | Aprobado | NUAM-62-paginador-filtro-una-pagina.png | A mano |
| PF-16 | Funcional | El paginador de arriba y el de abajo llevan a la misma página (NUAM-62, paso 3 del PR #16) | «Siguiente» arriba y «Siguiente» abajo abren la misma URL con las mismas filas | [PENDIENTE: comprobar a mano y guardar captura.] Lo visto el 20-12-2026: los dos paginadores muestran el mismo texto en PF-13 y PF-14. Las pruebas automatizadas comprueban que los dos `<nav>` tienen los mismos href | Pendiente | — | — |
| PI-01 | Integración | Flujo completo: CSV de 19 filas → grilla → log | Se graba el lote, aparece en la grilla y el auditor ve los eventos de carga | «16 calificaciones creadas y 3 actualizadas»; la grilla filtrada por «VINA» muestra 2 filas; el auditor ve los eventos «Carga masiva». Flujo en 2,9 s | Aprobado | PI-01a.png, PI-01b.png | Script |
| PS-01 | Seguridad | Corredor B abre por URL la calificación de A (C12-2 · PT-06) | Acceso denegado; sin cambios | Detalle, modificar y eliminar (GET y POST) respondieron 404; luego el corredor A abrió su calificación sin cambios (200) | Aprobado | PS-01.png | Script |
| PS-02 | Seguridad | Aislamiento en la grilla (C11-5) | B no ve las calificaciones locales de A | La grilla de B no muestra QA-HDU | Aprobado | PS-02.png | Script |
| PS-03 | Seguridad | Roles y sesión (PT-07) | Consultor sin ingreso ni carga; técnico sin negocio ni log; anónimo al login | Consultor: 403 en /ingreso/ y /carga/. Técnico: 403 en /calificaciones/ y en el log del admin; 200 en usuarios. Anónimo: redirige a /login/ | Aprobado | PS-03a.png, PS-03b.png | Script |
| PS-04 | Seguridad | CSV malicioso | Rechaza binarios renombrados y fórmulas | «El archivo no es un CSV de texto (parece un Excel u otro binario renombrado)»; la fórmula =HYPERLINK se rechaza en la fila 22 (PF-10) | Aprobado | PS-04.png, PF-10.png | Script |
| PS-05 | Seguridad | Alterar la llave y el corredor desde F12 al modificar | El servidor ignora los valores alterados | Se habilitaron y cambiaron instrumento, secuencia y corredor: la calificación siguió como QA-HDU, secuencia 10001, corredor A; no existe ninguna con ALTERADO-F12 | Aprobado | PS-05.png | Script |
| PS-06 | Seguridad | Quitar desde F12 el mínimo de la secuencia | El servidor rechaza la secuencia 9.999 | «Revise los campos marcados en el paso 1» y junto al campo «Debe ser mayor a 10.000»; no se grabó | Aprobado | PS-06.png | Script |
| PS-07 | Seguridad | Fuerza bruta: 5 contraseñas equivocadas para `operador_a` y luego la correcta (observación 2.1.5.10) | Al 5.º fallo se bloquea 15 minutos por cuenta e IP; la clave correcta no entra mientras dure; el administrador técnico puede levantarlo | 09-12-2026: al 5.º intento, HTTP 429 con «Acceso bloqueado temporalmente por demasiados intentos fallidos.»; con la clave correcta siguió bloqueado; `admin_tecnico` vio el registro en Axes › Access attempts, lo borró y `operador_a` entró. Reprueba local del 20-12-2026 (a mano, rama `feature/NUAM-62-paginador`): tras 5 intentos de fuerza bruta, `/login/` mostró «Acceso bloqueado temporalmente por demasiados intentos fallidos.» y el aviso de 5 intentos y 15 minutos. [PENDIENTE: cuenta usada, código HTTP 429 y si la clave correcta siguió bloqueada] | Aprobado | PS-07a.png, PS-07b.png; reprueba: PS-07-bloqueo-local.png | Script; reprueba a mano |
| PS-08 | Seguridad | Encabezados de seguridad y escaneo OWASP ZAP 2.16.1 en modo producción (`DJANGO_DEBUG=0`), sin sesión (NUAM-57) | Todas las páginas envían Content-Security-Policy; la cookie `csrftoken` es HttpOnly; ZAP sin alertas altas ni medias | 09-12-2026: CSP en todas las respuestas y sin errores de CSP en la consola al recorrer inicio, mantenedor, ingreso, carga, auditoría y administración; `csrftoken` con HttpOnly. ZAP: 0 altas, 0 medias, 2 bajas del servidor de desarrollo (`Server` y un estático sin `X-Content-Type-Options`), antes 1 media y 3 bajas | Aprobado | PS-08-zap.png, PS-08-zap.html | Script |
| PS-09 | Seguridad | Aislamiento por corredor con la grilla paginada (NUAM-62, paso 8 del PR #16) | El operador del Corredor B ve solo las oficiales y sus locales: ninguna local del Corredor A, ni en el total ni en las filas ni en las páginas 2 y 999 | 20-12-2026: el operador del Corredor B, en Inicio (`/`), vio «Resumen de Corredor B (ficticio)» con Registros visibles 1 (oficiales + locales del corredor) y Ajustes locales 0. En la misma sesión el Corredor A ve 20 (19 locales y 1 oficial). [PENDIENTE: captura de la grilla `/calificaciones/` del Corredor B.] Las pruebas automatizadas de `test_paginacion.py` comprueban totales, filas y páginas 2 y 999 para el Corredor B | Parcial | NUAM-62-paginador-aislamiento-corredor-b.png | A mano |
| PR-01 | Rendimiento | Importar un CSV de 1.000 filas (PT-11a) | ≤ 30 s, sin parciales (meta de la U2) | Validación 0,77 s + grabado 5,36 s = 6,13 s; 1.000 creadas | Aprobado | PR-01.txt | Script |
| PR-02 | Rendimiento | Grilla con 10.000 calificaciones y 20 usuarios concurrentes (PT-11b) | p95 ≤ 2 s y error < 1 % (meta de la U2) | 500 peticiones: mediana 0,625 s, p95 1,200 s, máximo 1,497 s, 0 errores | Aprobado | PR-02.txt | Script |
| PT-09 | Respaldo | Respaldar, restaurar en base aislada y comparar | Cantidades, suma de factores y huella de llaves iguales | 10.000 calificaciones, 300.000 factores, 1.030 eventos, suma 12193,21114453 y misma huella MD5 en origen y copia (1 s) | Aprobado | PT-09.txt | Script |
| PT-10 | Compatibilidad | Login, filtros, ingreso y carga en escritorio y 390 px, en Chrome y Edge | Sin desbordes ni funciones perdidas | 09-12-2026, Google Chrome de escritorio en Windows (ejecutó Mauro): login, filtro con resultados (2026) y sin resultados, grilla con columnas fijas hasta F37, ingreso del ejemplo del HDU (F8 = 0,52277431, suma 1,00000000) y carga de `carga_valida_nuam.csv` (filas con vía «Archivo» en la grilla), sin desbordes. 390 px revisado en Chromium sin interfaz (01-12-2026). Edge sin ejecutar. Hallazgos D-07 y D-08, de severidad baja | Parcial | PT-10a.png a PT-10c.png (Chromium); PT-10d.png a PT-10i.png (Chrome); D-07.png | Mauro |
| PU-01 | Usabilidad | Una persona de otro grupo ingresa el ejemplo del HDU y carga el CSV sin ayuda | Completa la tarea; se anota dónde duda | [PENDIENTE: ejecutar en la clase con otro grupo y anotar dónde dudó] | Pendiente | — | — |
| PA-01 | Automatizada | Suite de pruebas de Django (PT-01 a PT-08 y casos de las clases 11 y 12) | Todas aprobadas | 66 pruebas aprobadas en PostgreSQL 16 y en SQLite. Antes de NUAM-62 (`main`): 128 ejecutadas, 127 OK y 1 saltada en SQLite. 20-12-2026, rama `feature/NUAM-62-paginador` (commit `ee00369`, PR #16 sin integrar): SQLite 146 ejecutadas, 145 OK, 1 saltada (el disparador del log, que solo existe en PostgreSQL), 0 fallidas; PostgreSQL 18 local 146 ejecutadas, 146 OK, 0 saltadas, 0 fallidas; `ruff check .` sin observaciones. [PENDIENTE: PostgreSQL 16 de producción] | Aprobado | `python manage.py test core` | Script |
| PA-02 | Accesibilidad | Auditoría WCAG 2.1 A/AA con axe-core en 14 pantallas y recorrido con teclado (NUAM-43) | Sin hallazgos; foco visible; errores enlazados al campo | 14 pantallas, 0 hallazgos (antes: contraste insuficiente en 10 pantallas, login sin título principal y tabla sin foco). «Saltar al contenido» con el primer Tab, pestañas con flechas y foco visible, monto con error marcado con `aria-invalid` | Aprobado | PA-02a.png, PA-02b.png, PA-02c.png, PA-02.json | Script |
| PA-03 | Accesibilidad | Paginador con teclado y lector de pantalla (NUAM-62, paso 4 del PR #16) | Con Tab se llega a los enlaces de los dos paginadores con foco visible y Enter los activa; el lector los anuncia como «Paginación de calificaciones, arriba» y «…, abajo» | [PENDIENTE: recorrer con teclado y lector de pantalla y guardar captura.] Las pruebas automatizadas comprueban los `aria-label`, `aria-current="page"` y la ausencia de scripts y estilos inline | Pendiente | — | — |

## Resumen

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

Ningún caso falló. De NUAM-62 quedan abiertos PF-16 y PA-03 (pendientes) y PS-09 (parcial): esperan una
verificación a mano con captura. Los hallazgos de la revisión de calidad y de esta ejecución están en `DEFECTOS.md`.

## Cómo repetir la ejecución

```bash
# 1. Base recreada (solo desarrollo)
python manage.py flush --no-input && python manage.py seed_demo --password "<clave>"
# 2. Aplicación corriendo en otra terminal
python manage.py runserver
# 3. Casos funcionales, de integración y de seguridad (requiere: pip install playwright requests && playwright install chromium)
python pruebas/ejecutar_matriz.py --url http://127.0.0.1:8000 --clave "<clave>"
# 4. Rendimiento
python pruebas/rendimiento.py carga --url http://127.0.0.1:8000 --clave "<clave>" --filas 1000
python manage.py shell < pruebas/poblar_volumen.py
python pruebas/rendimiento.py consulta --url http://127.0.0.1:8000 --clave "<clave>" --usuarios 20 --peticiones 25
# 5. Respaldo y restauración (PostgreSQL)
PGHOST=127.0.0.1 PGUSER=nuam_app PGPASSWORD=<clave> bash pruebas/respaldo_restauracion.sh nuam
```
