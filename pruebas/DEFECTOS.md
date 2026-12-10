# Registro de defectos · EVA 3 (clase 13)

Severidad según la clase 13: **Bloqueante** (impide demostrar una historia Must o expone datos de otro
corredor) · **Alta** (no se cumple una regla del HDU) · **Media** (funciona, con errores de mensajes o de
usabilidad) · **Baja** (detalles visuales o de redacción).

Las ejecuciones del 01-12-2026 y del 09-12-2026 no dejaron casos fallidos ni defectos bloqueantes o altos.
Los defectos vienen de la revisión de calidad del 01-12-2026, de la ejecución de la matriz, de PT-10 en
Chrome y del retest de QA. Cada corrección se hizo en una rama propia, con una prueba que reproduce el
defecto, y Polette la integró en `main`. El retest de QA lo hace Alejandra (NUAM-46); la evidencia está
en `pruebas/evidencia/`.

Actualizado: 10-12-2026. Retest local asistido de Alejandra en `fix/D-09-retest`, sobre `bbac756`. D-05 no aprobado por presentación del monto en el detalle; D-02 pendiente en PostgreSQL. La rama aún no se integra en `main`.

| ID | Severidad | Caso | Descripción y corrección | Corrigió | Estado |
|---|---|---|---|---|---|
| D-01 | Media | Revisión QA (ingreso con un monto de 20 dígitos) | Un monto que excedía la precisión de la base producía un error 500 al grabar en el ingreso manual y un mensaje genérico al confirmar la carga CSV. Ahora `core/calculo.py` → `validar_monto()` admite hasta 16 dígitos enteros y lo informa por campo o por fila | Mauro (`fix/D-01`) | **Verificado** 09-12-2026, Alejandra: en el ingreso guiado, 99999999999999999999 en la columna 8 → «Monto col. 8: supera el máximo permitido. Ingrese un monto de hasta 16 dígitos enteros.» en la banda sobre el formulario, campo marcado en rojo, sin error 500 (`D-01-retest.png`) |
| D-02 | Media | Revisión QA (código) | El log estaba protegido a nivel de objeto, pero `QuerySet.update` o `delete` lo modificaban. Ahora un disparador de PostgreSQL (migración 0005) rechaza UPDATE (salvo la marca de entrega) y DELETE | Mauro (`fix/D-02`) | Corregido; retest de QA pendiente (requiere PostgreSQL). El 10-12-2026 la suite en SQLite terminó con 118 pruebas, OK (skipped=1); la omitida es la del disparador SQL. No verificado en PostgreSQL. |
| D-03 | Baja | PF-07 | El detalle mostraba la última modificación sin segundos, aunque el log sí los registra. Ahora la muestra con segundos | Mauro (`fix/seguridad-csp-d03-d04`) | **Verificado** 09-12-2026, Alejandra: calificación ficticia RETESTD03 → «Última modificación: 09-12-2026 17:22:16» al grabar y «09-12-2026 17:26:35» tras cambiar el monto de la columna 8 de 100 a 200 (`D-03-retest-a.png`, `D-03-retest.png`) |
| D-04 | Baja | PF-03 | El aviso de la secuencia mínima lo mostraba el navegador en su idioma. Ahora lo responde el servidor en español junto al campo, y la etiqueta indica «mayor a 10.000» | Mauro (`fix/seguridad-csp-d03-d04`) | **Verificado** 10-12-2026, Alejandra (ejecución asistida en Chrome local): secuencia 9999 → «Debe ser mayor a 10.000.» junto al campo, sin validación mínima del navegador (`D-04-retest.png`). La captura anterior se renombró de `D-05.jpeg` a `D-04-retest.jpeg`. |
| D-05 | Baja | Revisión QA (montos con más de 2 decimales) | El factor se calculaba con el monto ingresado (100,555) y la base lo guardaba redondeado (100,56). Ahora el ingreso, la modificación y el CSV aceptan como máximo 2 decimales y la base guarda el monto exacto (NUMERIC(24,8)) | Mauro (`fix/D-05`) | **No aprobado** 10-12-2026, Alejandra (ejecución asistida en Chrome local): 100,555 se rechaza; al retirar solo el patrón HTML para comprobar el servidor, responde «admite como máximo 2 decimales» (`D-05-retest.png`). 100,55 calcula y graba como 100.55000000 en SQLite, y Modificar conserva 100,55, pero el detalle muestra **101** (`D-05-retest-guardado.png`). Causa: `floatformat:"0g"` en `core/templates/core/detalle.html` elimina los decimales visibles. Requiere corrección y nuevo retest del detalle. |
| D-06 | Baja | Revisión QA (CSV) | Con un salto de línea dentro de una celda entre comillas, el número de fila informado se desfasaba. Ahora se informa la línea real | Mauro (`fix/D-06`) | **Verificado (automatizado)** 10-12-2026, Alejandra: `test_carga_csv_d06.py` aprobado dentro de la suite de 118 pruebas; error informado en línea 4 tras una celda con salto de línea (`retest-2026-12-10.txt`). |
| D-07 | Media | PT-10 en Chrome (09-12-2026) | Al pegar un monto con un espacio antes o después, el navegador bloqueaba «Calcular factores» con un aviso genérico. Ahora el patrón admite espacios alrededor del número (evidencia `D-07.png`) | Mauro (`fix/D-07-D-08`) | **Verificado** 10-12-2026, Alejandra (ejecución asistida en Chrome local): monto col. 25 « 71.298.705  » con montos del HDU → calcula sin aviso de formato; F25 = 0,19335488 (`D-07-retest.png`). |
| D-08 | Baja | PT-10 en Chrome (09-12-2026) | Los mensajes de éxito se mostraban con borde gris y sin el fondo verde, porque Django los marca como «success» y la hoja de estilos solo coloreaba «exito» e «info». Ahora «success» usa el estilo verde | Mauro (`fix/D-07-D-08`) | **Verificado** 09-12-2026, Alejandra: «Calificación grabada y registrada en el log de auditoría.» y «Paso 3: revise los factores calculados…» aparecen en banda verde (`D-03-retest-a.png`, `D-03-retest.png`) |
| D-09 | Baja | Retest de D-03 (09-12-2026) | Al abrir «Modificar», el campo «Factor de actualización» mostraba `0E-8` (notación científica) en vez de 0. Grabar funcionaba, pero el valor confundía. Ahora el formulario lo muestra en notación decimal | Mauro (`fix/D-09-retest`) | **Verificado** 10-12-2026, Alejandra (ejecución asistida en Chrome local): Modificar la calificación ficticia RETESTD03R2 → factor de actualización 0,00000000 visible, valor HTML 0.00000000, sin 0E-8 (`D-09-retest.png`). |

## Decisión pendiente (no es un defecto)

Fila 7 del CSV de prueba (VINA-VALLE, secuencia 10006): con redondeo ROUND_HALF_UP la suma de los factores
8 a 19 queda en 1,00000001 y la fila se rechaza, porque la regla vigente es «suma ≤ 1 sin ajustes
silenciosos». La clase 11 indica definir esta regla con el docente.
