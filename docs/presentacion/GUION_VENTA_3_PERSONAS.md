# Guion de la presentación de venta de NUAM (3 personas)

Presentación: `docs/presentacion/NUAM_presentacion_venta.pptx` (14 diapositivas). Público: evaluadores de INACAP.
Duración: unos 10 min 40 s de presentación y 4 min de demostración en vivo.

Cada diapositiva tiene sus notas del orador en el .pptx. Las notas empiezan con `[P1]`, `[P2]` o `[DEMO]` y
terminan con el pie que da paso a la siguiente. El equipo decide quién es P1, P2 y DEMO
(**pendiente**: asignar los nombres antes del ensayo).

| Rol | Le toca |
|---|---|
| P1 | Apertura, problema, solución, a quién sirve y, después de la demo, lo que viene, el equipo y el cierre |
| P2 | Funciones, precisión del cálculo, seguridad y cumplimiento, arquitectura, calidad y AWS |
| DEMO | Demostración en vivo en https://52-202-230-74.sslip.io |

## Flujo y tiempos

| Tiempo | Diap. | Habla | Tema | Pie de entrega |
|---|---|---|---|---|
| 0:00–0:40 | 1 | P1 | Portada: quiénes somos y qué es NUAM | «Partamos por el problema.» |
| 0:40–1:40 | 2 | P1 | Problema: planillas, errores, sin trazabilidad; 24 corredores (CMF) | «Para eso construimos NUAM.» |
| 1:40–2:25 | 3 | P1 | NUAM en una frase, con la bienvenida en AWS | «¿Y quién lo usa?» |
| 2:25–3:10 | 4 | P1 | A quién sirve y los 4 perfiles | «Ahora [P2] les muestra qué hace.» → **entrega a P2** |
| 3:10–4:00 | 5 | P2 | Qué hace: ingreso guiado, carga CSV, consulta y recuperación | «Lo más importante es que el cálculo sea exacto.» |
| 4:00–5:00 | 6 | P2 | Precisión: 30 factores, 8 decimales, suma 8–19 ≤ 1, caso HDU | «Además de exacto, tiene que ser seguro.» |
| 5:00–6:00 | 7 | P2 | Seguridad y cumplimiento; leyes 19.628, 21.719 y 21.663 | «Veamos cómo está construido.» |
| 6:00–7:00 | 8 | P2 | Arquitectura en EC2, copia del log en Atlas, proyección RDS y Elastic Beanstalk | «¿Y cómo sabemos que funciona?» |
| 7:00–8:00 | 9 | P2 | Calidad: 153 pruebas, 29 de 34 casos, rendimiento y defectos | «Y todo esto ya está en línea.» |
| 8:00–8:40 | 10 | P2 | Funcionando en AWS con HTTPS; recuperación con correo real | «Ahora lo verán en vivo.» → **entrega a DEMO** |
| 8:40–12:40 | 11 | DEMO | Demostración en vivo (pasos abajo) | «Con esto vieron el producto funcionando; [P1] cierra.» → **entrega a P1** |
| 12:40–13:30 | 12 | P1 | Lo que viene: prototipo, proyección y plan de mejora | «Esto lo construimos así.» |
| 13:30–14:10 | 13 | P1 | Equipo y metodología | «Para cerrar…» |
| 14:10–14:40 | 14 | P1 | Cierre y llamado a la acción; preguntas | — |

Si el tiempo aprieta, se acortan las diapositivas 12 y 13 (una frase cada una). Las tres pruebas de la demo
no se acortan.

## Antes de presentar (checklist)

- [ ] Laboratorio de AWS encendido; https://52-202-230-74.sslip.io/bienvenida/ responde. Usar la dirección
      con guiones: `https://52.202.230.74` da error de certificado, porque el certificado es del nombre sslip.io.
- [ ] Cuentas de prueba a mano (`operador_a`, `operador_b`, `auditor_b`): las contraseñas las tiene el equipo,
      no se escriben en este documento.
- [ ] Una ventana normal y otra privada en el navegador, para tener dos sesiones a la vez.
- [ ] Archivo `pruebas/carga_valida_nuam.csv` descargado en el equipo que presenta.
- [ ] Correo de la cuenta de prueba abierto, si se muestra la recuperación de contraseña.
- [ ] Plan B: el guion anterior decía «pasamos al video» si algo falla. **Pendiente**: confirmar que el video
      existe y está en el equipo; si no existe, se muestran las capturas de las diapositivas 5 a 10.

## Demostración en vivo (DEMO, unos 4 min)

Se sigue el guion de demo del equipo (`GUION_PRESENTACION_FINAL.md`, apartado «Demo») y se le agregan las
pruebas pedidas. Si algo falla, no se improvisa: se dice «pasamos al plan B».

**0. Bienvenida y login (20 s).** Abrir `/bienvenida/`, mostrar el caso del HDU de la portada y entrar con
«Iniciar sesión» como `operador_a`.

**1. Caso HDU, prueba que no puede fallar (1 min).** Ingreso guiado → datos del evento → montos:
col. 8 = 192.770.580, col. 9 = 64.161.878, col. 11 = 111.812.860, col. 25 = 71.298.705, col. 30 = 15.837.333 →
«Calcular factores». Se deben ver **0,52277431 · 0,17400052 · 0,30322517 · 0,19335488 · 0,04294924** y la
suma de los factores 8 a 19 = 1,00000000 → «Grabar».

**2. Consulta con paginador (30 s).** En «Mantenedor», filtrar, pasar a la página 2 y mostrar que el filtro se
conserva. Abrir la calificación recién grabada y **copiar su URL** (`/calificaciones/<número>/`).

**3. Otro corredor por URL, prueba que no puede fallar (1 min).** En la ventana privada entrar como
`operador_b` y pegar la URL copiada: responde **404** (no encontrada). Cerrar sesión y entrar como `auditor_b`
→ «Auditoría»: aparece el intento de acceso denegado de `operador_b` (el README indica que `auditor_b` revisa
el log del Corredor B, incluidos sus intentos de acceso denegado).

**4. El mismo CSV dos veces, prueba que no puede fallar (1 min).** Como `operador_a`, «Carga CSV» →
`carga_valida_nuam.csv` → vista previa → confirmar. Volver a subir **el mismo archivo**: la vista previa
marca las filas como «Actualizar» y, al confirmar, el resultado dice «0 calificaciones creadas» y el total de
registros no cambia (lo mismo que PF-11). Si el archivo ya se había cargado antes en AWS, la primera subida
también dirá «Actualizar»: se explica así y el punto sigue siendo que no se duplica.

**5. Recuperación de contraseña (opcional, 30 s).** En el login, «¿Olvidaste tu contraseña?» → correo de la
cuenta de prueba → llega un código de 8 dígitos (vigente 2 minutos) → nueva contraseña → «Recuperación
completada». Solo si queda tiempo: depende de que el correo llegue a tiempo.

## Preguntas probables

| Pregunta | Responde | Respuesta corta (con su fuente) |
|---|---|---|
| ¿La app Android ya funciona? | P2 | Es un prototipo de solo consulta, con datos de prueba (`docs/app-android`). No está publicado. |
| ¿Usan RDS o Elastic Beanstalk? | P2 | No todavía. Hoy todo corre en una EC2; RDS y Elastic Beanstalk son la proyección a producción (NUAM-59). |
| ¿Atlas está funcionando? | P2 | Sí, desde el 21-12-2026: la EC2 entrega el log cada minuto, sin duplicar; quedó con 0 eventos pendientes (NUAM-68). |
| ¿Qué defectos quedan? | P2 | D-05 (el detalle muestra un monto sin decimales) por corregir, y el retest de D-02 en PostgreSQL (`pruebas/DEFECTOS.md`). |
| ¿Qué casos de la matriz faltan? | P2 | 2 parciales y 3 pendientes de 34, entre ellos la prueba de usabilidad con otro grupo (PU-01) (`pruebas/MATRIZ_PRUEBAS.md`). |
| ¿Funciona en otros países? | P1 | La DJ 1948 es de Chile. La vista multipaís (Chile, Colombia y Perú) y la API de instrumentos de la Bolsa son plan de mejora. |

## Datos usados y su fuente

| Dato | Fuente |
|---|---|
| 153 pruebas automáticas (152 OK y 1 omitida en SQLite) | `python manage.py test core` en `main` (ff0527c), 21-12-2026 |
| 34 casos: 29 aprobados, 2 parciales, 3 pendientes | `pruebas/MATRIZ_PRUEBAS.md` |
| 6,13 s para 1.000 filas; p95 1,2 s con 20 usuarios | PR-01 y PR-02 de la matriz |
| 9 defectos: 7 verificados, D-05 no aprobado, D-02 con retest pendiente | `pruebas/DEFECTOS.md` |
| ZAP: 0 alertas altas y 0 medias | PS-08 (`pruebas/evidencia/PS-08-zap.png`) |
| Bloqueo de 15 min tras 5 intentos | PS-07 y `config/settings.py` |
| 24 corredores (CMF); 96 a 240 usuarios estimados | Informe del proyecto, §2 (la cifra de usuarios es un supuesto) |
| Leyes 19.628, 21.719 y 21.663 | Informe del proyecto, marco legal |
| Roles del equipo; Scrum con Kanban, 3 sprints del 18/11 al 9/12 | Informe del proyecto |
| Recuperación de contraseña en AWS con correo real | Comprobada por el equipo el 21-12-2026 (capturas de la diapositiva 10) |
| Atlas con 0 eventos pendientes | NUAM-68 en Jira y panel de inicio en AWS, 21-12-2026 |

## Capturas

- **Desde AWS (21-12-2026):** bienvenida (diap. 3), login, nueva contraseña y recuperación completada (diap. 10),
  panel de inicio con 0 eventos pendientes (diap. 8).
- **De `pruebas/evidencia/`, tomadas en local** y rotuladas «Captura de prueba local»: paginador (PF-14,
  diap. 5), caso HDU (PF-01b, diap. 6) y bloqueo (PS-07a, diap. 7).
- **Prototipo Android** (`docs/app-android/capturas/`, rama `feature/NUAM-66-app-android`): diap. 12.
