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
| 4b | App Android: splash, login, consulta y detalle | Pendiente |
| 4c | Otros módulos | Pendiente de aprobación |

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
| Paquete y nombre | `cl.inacap.nuam` · «NUAM» |
| Lenguaje y vistas | Kotlin + XML + ViewBinding; una Activity por pantalla (`SplashActivity`, `LoginActivity`, `CalificacionesActivity`, `DetalleActivity`) |
| minSdk | 24 |
| targetSdk, Kotlin, AGP | Pendiente: se fijan al crear el proyecto en la etapa 4b y se anotan aquí |
| Red | Retrofit; factores como texto → `BigDecimal` |
| Token en el teléfono | Cifrado con una llave del Android Keystore usando las APIs estándar (`KeyGenParameterSpec`, `Cipher` AES/GCM); sin criptografía propia. No se usa `EncryptedSharedPreferences` (Jetpack Security Crypto quedó obsoleto) |
| Mensajes | Diálogos estándar de Material (en lugar de SweetAlert, que no se mantiene) |
| Splash | Solo el logo «N»; sin animación Lottie por ahora |
| Colores | Temporales: azul `#1f63b5` y blanco, los de la web, hasta recibir el logo y la paleta definitivos |
| Servidor de pruebas | Emulador de Android Studio contra Django en el PC (`10.0.2.2:8000`). Solo la versión de depuración permite HTTP, y solo hacia `10.0.2.2`; la versión release es solo HTTPS. La URL de la API va en la configuración de compilación y no apunta a la EC2 de la entrega |
| Teléfono físico | Pendiente: necesita un servidor HTTPS aparte de la entrega |
| Archivos fuera del repo | `.gitignore` excluye `build/`, `.gradle/`, `local.properties` (ruta del SDK del equipo), los keystore de firma (`*.jks`, `*.keystore`, `keystore.properties`) y los `.apk`/`.aab` |

## Pendientes

- Logo y paleta definitivos.
- Servidor HTTPS para probar en el teléfono físico (no la EC2 de la entrega).
- Pruebas en PostgreSQL 16.
- Versiones de Kotlin, AGP y targetSdk (etapa 4b).
