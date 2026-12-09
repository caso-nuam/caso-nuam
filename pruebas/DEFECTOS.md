# Registro de defectos · EVA 3 (clase 13)

Severidad según la clase 13: **Bloqueante** (impide demostrar una historia Must o expone datos de otro
corredor) · **Alta** (no se cumple una regla del HDU) · **Media** (funciona, con errores de mensajes o de
usabilidad) · **Baja** (detalles visuales o de redacción).

Las ejecuciones del 01-12-2026 y del 09-12-2026 no dejaron casos fallidos ni defectos bloqueantes o altos.
Los defectos vienen de la revisión de calidad del 01-12-2026, de la ejecución de la matriz, de PT-10 en
Chrome y del retest de QA. Cada corrección se hizo en una rama propia, con una prueba que reproduce el
defecto, y Polette la integró en `main`. El retest de QA lo hace Alejandra (NUAM-46); la evidencia está
en `pruebas/evidencia/`.

Actualizado: 09-12-2026, con `main` en `4bc2ddb` más la rama `fix/D-09-retest`.

| ID | Severidad | Caso | Descripción y corrección | Corrigió | Estado |
|---|---|---|---|---|---|
| D-01 | Media | Revisión QA (ingreso con un monto de 20 dígitos) | Un monto que excedía la precisión de la base producía un error 500 al grabar en el ingreso manual y un mensaje genérico al confirmar la carga CSV. Ahora `core/calculo.py` → `validar_monto()` admite hasta 16 dígitos enteros y lo informa por campo o por fila | Mauro (`fix/D-01`) | **Verificado** 09-12-2026, Alejandra: en el ingreso guiado, 99999999999999999999 en la columna 8 → «Monto col. 8: supera el máximo permitido. Ingrese un monto de hasta 16 dígitos enteros.» en la banda sobre el formulario, campo marcado en rojo, sin error 500 (`D-01-retest.png`) |
| D-02 | Media | Revisión QA (código) | El log estaba protegido a nivel de objeto, pero `QuerySet.update` o `delete` lo modificaban. Ahora un disparador de PostgreSQL (migración 0005) rechaza UPDATE (salvo la marca de entrega) y DELETE | Mauro (`fix/D-02`) | Corregido; retest de QA pendiente (solo se comprueba en PostgreSQL) |
| D-03 | Baja | PF-07 | El detalle mostraba la última modificación sin segundos, aunque el log sí los registra. Ahora la muestra con segundos | Mauro (`fix/seguridad-csp-d03-d04`) | **Verificado** 09-12-2026, Alejandra: calificación ficticia RETESTD03 → «Última modificación: 09-12-2026 17:22:16» al grabar y «09-12-2026 17:26:35» tras cambiar el monto de la columna 8 de 100 a 200 (`D-03-retest-a.png`, `D-03-retest.png`) |
| D-04 | Baja | PF-03 | El aviso de la secuencia mínima lo mostraba el navegador en su idioma. Ahora lo responde el servidor en español junto al campo, y la etiqueta indica «mayor a 10.000» | Mauro (`fix/seguridad-csp-d03-d04`) | Corregido; retest de QA pendiente (la etiqueta ya se ve en `D-01-retest.png`) |
| D-05 | Baja | Revisión QA (montos con más de 2 decimales) | El factor se calculaba con el monto ingresado (100,555) y la base lo guardaba redondeado (100,56). Ahora el ingreso, la modificación y el CSV aceptan como máximo 2 decimales y la base guarda el monto exacto (NUMERIC(24,8)) | Mauro (`fix/D-05`) | Corregido; retest de QA pendiente |
| D-06 | Baja | Revisión QA (CSV) | Con un salto de línea dentro de una celda entre comillas, el número de fila informado se desfasaba. Ahora se informa la línea real | Mauro (`fix/D-06`) | Corregido; cubierto por `test_carga_csv_d06.py`; retest de QA pendiente |
| D-07 | Media | PT-10 en Chrome (09-12-2026) | Al pegar un monto con un espacio antes o después, el navegador bloqueaba «Calcular factores» con un aviso genérico. Ahora el patrón admite espacios alrededor del número (evidencia `D-07.png`) | Mauro (`fix/D-07-D-08`) | Corregido; retest de QA pendiente |
| D-08 | Baja | PT-10 en Chrome (09-12-2026) | Los mensajes de éxito se mostraban con borde gris y sin el fondo verde, porque Django los marca como «success» y la hoja de estilos solo coloreaba «exito» e «info». Ahora «success» usa el estilo verde | Mauro (`fix/D-07-D-08`) | **Verificado** 09-12-2026, Alejandra: «Calificación grabada y registrada en el log de auditoría.» y «Paso 3: revise los factores calculados…» aparecen en banda verde (`D-03-retest-a.png`, `D-03-retest.png`) |
| D-09 | Baja | Retest de D-03 (09-12-2026) | Al abrir «Modificar», el campo «Factor de actualización» mostraba `0E-8` (notación científica) en vez de 0. Grabar funcionaba, pero el valor confundía. Ahora el formulario lo muestra en notación decimal | Mauro (`fix/D-09-retest`) | Corregido, con `test_d09_el_factor_de_actualizacion_no_usa_notacion_cientifica`; retest de QA pendiente (`D-09.png` muestra el defecto) |

## Decisión pendiente (no es un defecto)

Fila 7 del CSV de prueba (VINA-VALLE, secuencia 10006): con redondeo ROUND_HALF_UP la suma de los factores
8 a 19 queda en 1,00000001 y la fila se rechaza, porque la regla vigente es «suma ≤ 1 sin ajustes
silenciosos». La clase 11 indica definir esta regla con el docente.
