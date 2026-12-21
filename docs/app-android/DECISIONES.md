# App Android NUAM · Decisiones (NUAM-66)

Registro de las decisiones de la prueba de concepto de la app móvil, para que otra persona (o
otro chat) pueda continuar. Solo se registra lo comprobado; lo demás va marcado «pendiente».

- Historia: [NUAM-66](https://maurovaldiviac.atlassian.net/browse/NUAM-66) · rama
  `feature/NUAM-66-app-android`.
- Es un proyecto **posterior a la entrega en curso**: no se integra a `main` ni se despliega en
  la EC2 de la entrega mientras el equipo no lo decida.

## Alcance

Prueba de concepto: splash, login, consulta paginada de calificaciones y detalle con los 30
factores, todo de solo lectura. Los demás módulos se agregan después, uno por uno, si se aprueban.

## Etapas

| Etapa | Qué incluye | Estado |
|---|---|---|
| 4a | API JSON (`api/`) con pruebas de aislamiento, roles y bloqueo | Hecha (ver «Pruebas») |
| 4b | App Android: splash, login, consulta y detalle | **Prototipo listo para mostrar** (21-12-2026, ver «Etapa 4b: resultado») |
| 4c | Otros módulos (ingreso, modificación, eliminación, carga CSV, log) | Pendiente de aprobación |
| Teléfono físico | Prueba en un teléfono real contra un servidor HTTPS | Pendiente: falta el servidor HTTPS aparte de la entrega |

## Backend: API (etapa 4a)

| Decisión | Detalle | Motivo |
|---|---|---|
| App aparte `api/` | Montada en `/api/v1/` con una sola línea en `config/urls.py` | No cambia ninguna vista, plantilla ni middleware de la web |
| Django REST Framework 3.18.3 | Solo JSON (sin API navegable) | La API navegable usa scripts y estilos dentro del HTML y choca con la CSP (NUAM-57) |
| django-rest-knox 6.0.0 | Token guardado como hash SHA-512, vence en 1 hora (`SESSION_COOKIE_AGE`), sin renovación automática | Igual que la sesión de la web; el `authtoken` de DRF guarda el token en texto plano y no vence |
| Sin `SessionAuthentication` | La cookie de la web no sirve en la API | Evita mezclar sesiones y la necesidad de CSRF en la API |
| Denegación por defecto | Todo endpoint exige token y `EsNegocio` (`has_business_access`); el rechazo queda en el log como DENEGADO | Mismas reglas que la web (RF-19) |
| Reutilizar la web | `visible_qualifications`, `has_business_access`, `registrar_denegado`, `FiltroForm`, `FILAS_POR_PAGINA` y `_numero_de_pagina` se importan sin modificarlos | Una sola fuente de las reglas: si cambian en la web, la API las sigue |
| Corredor | Sale siempre del usuario del token; parámetros como `broker` o `corredor` se ignoran | Aislamiento por corredor |
| Login | `authenticate(request, …)`: django-axes cuenta los intentos y bloquea por cuenta e IP (5 intentos, 15 minutos), compartido con la web. Tras un login correcto se envía `user_logged_in` (reinicia el contador y actualiza el último ingreso) | Mismo bloqueo que la web, sin cambiar su configuración |
| Bloqueo en JSON | Si la app envía `X-Requested-With: XMLHttpRequest`, axes responde el bloqueo (429) en JSON; la web sigue mostrando su página | Comportamiento propio de django-axes 9.1; no cambia ninguna configuración |
| Administrador técnico | El login responde 403 sin token y queda en el log como DENEGADO | No accede a datos de negocio |
| Log | Los ingresos exitosos no se registran (igual que la web); los accesos denegados sí | Mantener la regla de la web |
| Decimales | Factores y montos viajan como texto con 8 decimales y punto («0.52277431»), con el redondeo de la web (`redondear`, ROUND_HALF_UP) | La app los lee con `BigDecimal`, nunca como `double` |
| Caché | Todas las respuestas llevan `Cache-Control: no-store` | Igual que las páginas con sesión de la web |

### Endpoints

| Método y ruta | Respuesta |
|---|---|
| `POST /api/v1/auth/login/` `{username, password}` | 200 `{token, expira, usuario}` · 400 credenciales inválidas o faltantes · 403 perfil sin acceso · 429 cuenta bloqueada |
| `POST /api/v1/auth/logout/` | 204; anula solo ese token |
| `GET /api/v1/yo/` | Usuario, corredor y roles del token |
| `GET /api/v1/calificaciones/?page=&mercado=&origen=&ejercicio=&instrumento=` | `{count, page, num_pages, page_size, filtros_validos, results}`; 15 filas, mismo orden y filtros que la web |
| `GET /api/v1/calificaciones/<id>/` | Detalle con los 30 factores (`detalle_factores`); ajena o inexistente → 404 y log |

Sin token, con token inválido, vencido o anulado: 401. Con token pero sin perfil de negocio: 403.

### Base de datos

Una tabla nueva, `knox_authtoken`, creada por la migración de django-rest-knox (ver
`docs/BASE_DE_DATOS.md`). La API no tiene modelos propios.

### Pruebas (etapa 4a)

44 pruebas en `api/tests/`: login y token, bloqueo de axes, roles, aislamiento entre los
corredores A y B, y consulta (paginación, filtros, orden igual al de la web, 8 decimales).

| Entorno | Resultado (`manage.py test api core`) |
|---|---|
| SQLite | 197 ejecutadas, 196 OK, 1 saltada (el disparador del log, solo PostgreSQL), 0 fallidas |
| PostgreSQL 18 local | 197 ejecutadas, 197 OK, 0 fallidas |
| PostgreSQL 16 | Pendiente (no se despliega en la EC2 de la entrega) |

Se comprobó que las pruebas detectan fallas: al cambiar a propósito el detalle para no filtrar por
corredor, fallan 2 pruebas de aislamiento; al quitar `has_business_access` del permiso, fallan 3
de roles. Después se restauró el código.

`ruff check .`: sin observaciones en lo agregado. Queda una observación que ya estaba en `main`
(orden de imports en `core/views_recuperacion.py`, de NUAM-63); no se tocó porque es código de la
web.

## App Android (etapa 4b): decisiones aprobadas

| Decisión | Detalle |
|---|---|
| Ubicación | Carpeta `app-android/` en la misma rama |
| Paquete y nombre | `cl.inacap.nuam` · en el teléfono se llama «NUAM (prototipo)» |
| Versión | `versionName` `0.1.0-prototipo`, `versionCode` 1 |
| Lenguaje y vistas | Kotlin + XML + ViewBinding; una Activity por pantalla (`SplashActivity`, `LoginActivity`, `CalificacionesActivity`, `DetalleActivity`) |
| minSdk | 24 |
| targetSdk, compileSdk | 37 (Android 17) |
| Herramientas | Android Studio 2026.2 · Gradle 9.6.0 · Android Gradle Plugin 9.5.1 con Kotlin integrado (Kotlin Gradle Plugin 2.2.10; biblioteca estándar 2.2.20) · Java 17 · JDK de Android Studio (JBR 25) |
| Bibliotecas | core-ktx 1.20.0 · appcompat 1.8.0 · Material 1.14.0 · activity-ktx 1.13.1 · constraintlayout 2.2.2 · recyclerview 1.4.0 · lifecycle-runtime-ktx 2.11.1 · DataStore Preferences 1.3.0 · Retrofit 3.0.0 con converter-gson · JUnit 4.13.2 (las de la plantilla de Android Studio, más DataStore y Retrofit) |
| Red | Retrofit; factores como texto → `BigDecimal` |
| Token en el teléfono | Cifrado con una llave del Android Keystore usando las APIs estándar (`KeyGenParameterSpec`, `Cipher` AES/GCM) y guardado en **DataStore**; sin criptografía propia. En DataStore queda solo el texto cifrado, el vector de inicialización, el usuario, el corredor y los roles. No se usa `EncryptedSharedPreferences` (Jetpack Security Crypto quedó obsoleto) |
| Respaldo | `allowBackup="false"` y reglas de extracción que excluyen todo: la sesión no sale del teléfono |
| Mensajes | Diálogos estándar de Material (en lugar de SweetAlert, que no se mantiene) |
| Splash | Logo «N», nombre y un indicador mientras valida la sesión guardada; sin animación Lottie. Antes, Android 12 o superior muestra su propio splash con el ícono |
| Colores | Temporales: azul `#1f63b5` y blanco, los de la web, hasta recibir el logo y la paleta definitivos |
| Servidor de pruebas | Emulador de Android Studio contra Django en el PC (`10.0.2.2:8000`). Solo la versión de depuración permite HTTP, y solo hacia `10.0.2.2`; la versión release es solo HTTPS, sin excepciones (la compilación falla si la URL no empieza con `https://`). La URL de la API va en la configuración de compilación y no apunta a la EC2 de la entrega |
| Permiso de red local (Android 17) | Desde Android 17, una app con targetSdk 37 necesita `ACCESS_LOCAL_NETWORK` para conectarse a una IP de red local, y `10.0.2.2` lo es. Sin él, la conexión se queda esperando y vence (se comprobó en el emulador). El permiso se declara **solo** en `src/debug/AndroidManifest.xml` y la app lo pide al abrirse; el manifiesto de release no lo tiene (comprobado en el manifiesto final) |
| Acceso directo al detalle | Solo en depuración, `DetalleActivity` se puede abrir por `adb` con un id cualquiera, para mostrar el 404 de otro corredor. En release está cerrada (`exported="false"`, comprobado) |
| Que se vea que es un prototipo | Franja fija en todas las pantallas: «Prototipo en desarrollo · solo consulta · datos de prueba». Bajo el botón de ingreso: «Versión de prueba. Algunas funciones aún no están disponibles.». No hay botones de funciones que no existen (ni «¿Olvidaste tu contraseña?», ni ingresar, modificar, eliminar o cargar) |
| Diseño | Mismos colores (tokens de `core/static/core/app.css`, tomados del Figma), textos y orden que la web: marca y login como `login.html`, filtros y paginador como `calificaciones.html` y `_paginacion.html`, detalle como `detalle.html` |
| Accesibilidad | Textos en `sp` (siguen el tamaño de letra del sistema), botones y tarjetas de al menos 48 dp, descripción de contenido en los íconos, la flecha de volver y cada tarjeta y factor; títulos marcados como encabezado; mensajes de error anunciados (región en vivo). Con letra grande el detalle pasa a una columna |
| Errores de la API | 400 con mensaje → se muestra el mensaje de la API; 400 sin mensaje JSON → «El servidor respondió con un error (400)» (por ejemplo, Django rechaza el host). 401 → «Su sesión venció». 403 → mensaje de la API. 404 → «Calificación no encontrada». 429 → mensaje de bloqueo de la web. Sin red → «No se pudo conectar con el servidor» y en Logcat (filtro `NUAM`) solo el tipo de error |
| Teléfono físico | Pendiente: necesita un servidor HTTPS aparte de la entrega |
| Archivos fuera del repo | `.gitignore` excluye `build/`, `.gradle/`, `local.properties` (ruta del SDK del equipo), los keystore de firma (`*.jks`, `*.keystore`, `keystore.properties`) y los `.apk`/`.aab` |

## Etapa 4b: resultado

Prototipo listo para mostrar en Android Studio. Cómo hacerlo, paso a paso:
[`app-android/README.md`](../../app-android/README.md).

### Comprobación de la API antes de construir las pantallas

Con Django local se comprobó que existen y responden como los usa la app: `POST /api/v1/auth/login/`
(400 sin datos, 200 con token, 403 para `admin_tecnico`), `GET /api/v1/calificaciones/` (página de 15
con `count`, `num_pages` y `filtros_validos`), `GET /api/v1/calificaciones/<id>/` (30 factores) y
`POST /api/v1/auth/logout/` (204; después el mismo token responde 401).

### Pruebas

| Prueba | Resultado |
|---|---|
| `gradlew assembleDebug` | Compila |
| `gradlew assembleRelease` | Compila con una URL `https://`; con una `http://` falla a propósito («La versión release solo admite HTTPS») |
| Pruebas unitarias (`testDebugUnitTest`) | 12 OK: lectura del JSON real de la API (página y detalle del HDU), factores con `BigDecimal` (sin pérdida frente a `double`), coma y 8 decimales, montos como la web, fecha y hora de Chile, y traducción de cada código HTTP |
| Lint de Android | 0 errores, 7 advertencias: hay versiones más nuevas de Gradle (9.9.4) y AGP (9.5.3); «la app no debería tener su propio splash» (el alcance lo pide); `accessibilityHeading` solo se usa desde API 28 (en API 24 a 27 se ignora); un fondo pintado dos veces en la franja |
| Django (`manage.py test api core`, SQLite) | 197 ejecutadas, 196 OK, 1 saltada (el disparador del log, solo PostgreSQL) |
| `ruff check .` | Sin observaciones en lo agregado. Sigue la de `core/views_recuperacion.py`, que ya estaba en `main` y se corrige en el PR #22 (NUAM-67) |

### Recorrido en el emulador

Emulador Pixel 9, API 37 (Android 17, imagen con Google Play), contra Django local en
`127.0.0.1:8000` con `DJANGO_DEBUG=1` y `10.0.2.2` en `DJANGO_ALLOWED_HOSTS`. Datos: `seed_demo` y
`app-android/demo/datos_demo.py`.

| Caso | Resultado |
|---|---|
| Clave incorrecta | «Usuario o contraseña incorrectos.» |
| `admin_tecnico` | «Su perfil no tiene acceso a la aplicación móvil.», sin token |
| Bloqueo (6 claves incorrectas con `consultor_a`) | «Acceso bloqueado temporalmente…» (429). Después se ejecutó `axes_reset` |
| Login de `operador_a` | Entra a la consulta; la barra muestra «Corredor A (ficticio) · operador_a» |
| Sesión guardada | Al cerrar y abrir la app entra directo (token cifrado en DataStore, validado con `/yo/`) |
| Consulta | «Página 1 de 2 · 22 registros encontrados», paginador arriba y abajo, etiquetas Local y Oficial |
| Página 2 | 7 registros, «Anterior» visible, termina en `INSTR-A` (Oficial) |
| Filtro sin resultados (ejercicio 2020) | «No se encontraron registros para los filtros seleccionados.» |
| Detalle del ejemplo del HDU (`INSTR-A`) | F8 = 0,52277431 · F9 = 0,17400052 · F11 = 0,30322517 · F25 = 0,19335488 · F30 = 0,04294924; suma 8–19 = 1,00000000; los 30 factores, con monto donde lo hay |
| Calificación de otro corredor (id del Corredor B por `adb`) | API 404; la app muestra «Calificación no encontrada» |
| Cerrar sesión | Confirma, la API responde 204, la app vuelve al login con «Sesión cerrada.» y al abrirla de nuevo pide ingresar |
| Letra del sistema al 150 % | Los textos crecen; el detalle pasa a una columna. El título de la barra se corta con «…» |
| Contraste (WCAG 2.1 AA) | Calculado con los colores de la app: franja 15,3:1, texto 13,8:1, texto secundario 5,3:1, botón 6,0:1, etiqueta Oficial 7,3:1, etiqueta Local 5,9:1, error 5,9:1, suma 6,2:1; todos sobre 4,5:1 |

Capturas de cada pantalla y un video de 45 segundos del recorrido en
[`docs/app-android/capturas/`](capturas/). En el video la clave se escribió antes de empezar a
grabar: Android 17 muestra un instante la última letra tecleada y no se quería dejar ninguna
letra de la clave a la vista. Los diálogos del sistema (permiso) salen en inglés porque el
emulador está en inglés; la app está toda en español.

## Pendientes

- **Etapa 4c**: los demás módulos (ingreso, modificación, eliminación, carga CSV, log), si se
  aprueban.
- **Teléfono físico con HTTPS**: un servidor HTTPS de pruebas aparte de la EC2 de la entrega, y
  compilar la versión release con `-PNUAM_API_URL=https://…`. La release no está firmada.
- Logo y paleta definitivos (hoy: la «N» y los colores de la web).
- Fuente Inter: la web la usa; la app usa la del sistema (Roboto). Pendiente decidir si se incluye.
- Título de la barra con letra muy grande: hoy se corta con «…».
- Revisión con TalkBack en un teléfono: las descripciones están puestas, pero el recorrido con
  lector de pantalla no se hizo.
- Actualizar Gradle (9.9.4) y AGP (9.5.3) cuando se retome.
- Pruebas en PostgreSQL 16.
