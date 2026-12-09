# Registro de defectos · EVA 3 (clase 13)

Severidad según la clase 13: **Bloqueante** (impide demostrar una historia Must o expone datos de otro
corredor) · **Alta** (no se cumple una regla del HDU) · **Media** (funciona, con errores de mensajes o de
usabilidad) · **Baja** (detalles visuales o de redacción).

La ejecución del 01-12-2026 no dejó casos fallidos. No hay defectos bloqueantes ni altos, por lo que `main`
queda estable para la EVA 3. Los defectos siguientes vienen de la revisión de calidad independiente del
01-12-2026 y de la ejecución de la matriz. Por decisión del grupo se documentan como limitaciones y no se
corrigen antes de la EVA 3 (alcance congelado).

| ID | Severidad | Caso | Descripción | Responsable | Estado |
|---|---|---|---|---|---|
| D-01 | Media | Revisión QA (ingreso con un monto de 20 dígitos) | Un monto que excede la precisión de la base (18 dígitos con 2 decimales), por ejemplo 99999999999999999999 en la columna 8, produce un error 500 al grabar en el ingreso manual. En la carga CSV la fila pasa la vista previa y la confirmación falla con un mensaje genérico, sin grabado parcial. Corrección propuesta: validar la cantidad de dígitos en `core/calculo.py` antes de grabar, con un mensaje por campo o por fila | [PENDIENTE: asignar] | Documentado como limitación |
| D-02 | Media | Revisión QA (código) | El log de auditoría está protegido a nivel de objeto (`AuditEvent.save` y `delete`), pero una operación masiva por código (`QuerySet.update` o `delete`) sí lo modifica. La interfaz y el admin no permiten editarlo. Corrección propuesta: permisos de base de datos solo de inserción para el rol de la aplicación o un disparador en PostgreSQL | [PENDIENTE: asignar] | Documentado como limitación |
| D-03 | Baja | PF-07 | El detalle muestra la hora de última modificación sin segundos, por lo que dos cambios en el mismo minuto se ven con la misma hora. El log de auditoría sí registra los segundos | [PENDIENTE: asignar] | Mejora futura |
| D-04 | Baja | PF-03 | El aviso de la secuencia mínima lo muestra el navegador, en su idioma («Value must be greater than or equal to 10001» en un navegador en inglés). El servidor responde en español (PS-06) | [PENDIENTE: asignar] | Mejora futura |
| D-05 | Baja | Revisión QA (montos con más de 2 decimales) | El factor se calcula con el monto exacto, pero la base guarda el monto redondeado a 2 decimales | [PENDIENTE: asignar] | Mejora futura |
| D-06 | Baja | Revisión QA (CSV) | Si una celda del CSV trae un salto de línea entre comillas, el número de fila informado en los errores puede desfasarse | [PENDIENTE: asignar] | Mejora futura |
| D-07 | Media | PT-10 en Chrome (09-12-2026) | Al pegar un monto con un espacio antes o después (por ejemplo «71.298.705 »), el navegador bloquea «Calcular factores» con el aviso genérico «Utiliza un formato que coincida con el solicitado», sin indicar que el problema es el espacio. El servidor ya quitaba los espacios; el bloqueo venía del patrón de la pantalla. Corrección: el patrón admite espacios alrededor del número (evidencia `D-07.png`) | Mauro | Corregido en `fix/D-07-D-08`, pendiente de retest QA |
| D-08 | Baja | PT-10 en Chrome (09-12-2026) | Los mensajes de éxito («Calificación grabada…», «Carga confirmada…») se mostraban con borde gris y sin el fondo verde, porque Django los marca como «success» y la hoja de estilos solo coloreaba «exito» e «info». Corrección: «success» usa el mismo estilo verde (evidencia `PT-10h.png` antes, `D-08.png` después) | Mauro | Corregido en `fix/D-07-D-08`, pendiente de retest QA |

## Decisión pendiente (no es un defecto)

Fila 7 del CSV de prueba (VINA-VALLE, secuencia 10006): con redondeo ROUND_HALF_UP la suma de los factores
8 a 19 queda en 1,00000001 y la fila se rechaza, porque la regla vigente es «suma ≤ 1 sin ajustes
silenciosos». La clase 11 indica definir esta regla con el docente.
