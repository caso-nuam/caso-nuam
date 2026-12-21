# App Android NUAM (prototipo) · NUAM-66

**Prototipo en desarrollo: solo consulta y con datos de prueba.** No reemplaza la web, no se
integra a `main` y no se despliega en la EC2 de la entrega. Las decisiones, las versiones y lo que
falta están en [`docs/app-android/DECISIONES.md`](../docs/app-android/DECISIONES.md).

Qué hace: splash, inicio de sesión contra la API de NUAM (`/api/v1/`), consulta paginada de
calificaciones (15 por página, con los filtros de la web y la etiqueta Oficial/Local), detalle con
los 30 factores (coma decimal, 8 decimales, leídos con `BigDecimal`) y cierre de sesión. No ingresa,
modifica, elimina ni carga CSV: esos botones no existen en la app.

Capturas y un video corto del recorrido: [`docs/app-android/capturas/`](../docs/app-android/capturas/).

## Cómo mostrarla en Android Studio

Se necesita el PC con el repositorio, el entorno de Python del proyecto y Android Studio
(probado con la versión 2026.2 y su JDK incluido). La app de depuración habla con Django en el
mismo PC; no usa la EC2.

### 1. Levantar Django en el PC

En una terminal de PowerShell, en la carpeta del repositorio y con el entorno virtual del proyecto
activado. Usa tu base local de desarrollo (la del `.env`, o SQLite si no hay `POSTGRES_DB`), nunca
la de producción.

```powershell
python manage.py migrate
```

Si la base aún no tiene las cuentas de prueba, créalas con una clave de al menos 12 caracteres
que elijas tú (no queda escrita en ningún archivo). Si ya las tienes, sáltate este paso: volver a
correrlo les cambia la clave a todas.

```powershell
python manage.py seed_demo --password "<clave de al menos 12 caracteres>"
```

Carga 22 calificaciones ficticias más (para tener página 2) y una del Corredor B. Se puede correr
varias veces; al final escribe el id de la calificación del Corredor B, que sirve para probar el 404.

```powershell
python manage.py shell -c "exec(open('app-android/demo/datos_demo.py', encoding='utf-8').read())"
```

Levanta el servidor con depuración y aceptando el host `10.0.2.2` (así ve el emulador al PC):

```powershell
$env:DJANGO_DEBUG = "1"; $env:DJANGO_ALLOWED_HOSTS = "127.0.0.1,localhost,10.0.2.2"; python manage.py runserver 127.0.0.1:8000
```

Deja esa terminal abierta durante la presentación.

### 2. Abrir el proyecto

1. Android Studio › **File › Open** › elegir la carpeta **`app-android`** (no la raíz del
   repositorio).
2. Esperar a que termine la sincronización de Gradle (la primera vez descarga dependencias).
   Si pregunta por el JDK, usar el que trae Android Studio.
3. Android Studio crea `app-android/local.properties` con la ruta del SDK de tu equipo. Ese
   archivo no se sube al repositorio (está en `.gitignore`).

### 3. Crear el emulador (una sola vez)

1. **Device Manager › + › Create Virtual Device**.
2. Teléfono **Pixel 9** › imagen del sistema **API 37** (Android 17), con Google Play o Google APIs.
3. **Finish** y encenderlo con ▶.

### 4. Ejecutar

1. Arriba, la configuración **app** y la variante **debug** (la que viene por defecto).
2. **Run ▶**. La app se instala como «**NUAM (prototipo)**», versión `0.1.0-prototipo`.
3. La primera vez Android 17 pregunta si la app puede encontrar y conectarse a **dispositivos
   cercanos**: hay que **permitir**. Es el permiso de red local que Android 17 exige para llegar a
   `10.0.2.2`; solo lo pide la versión de depuración.

### 5. Usuarios de prueba

| Usuario | Para mostrar |
|---|---|
| `operador_a` | Recorrido completo: consulta, página 2, filtros, detalle y cierre de sesión |
| `admin_tecnico` | «Su perfil no tiene acceso a la aplicación móvil.» (no entra) |
| Cualquier usuario con una clave incorrecta | «Usuario o contraseña incorrectos.» |

La clave es la que se le dio a `seed_demo`. No está escrita en el repositorio.

### 6. Recorrido sugerido (como el video)

1. Ingresar con `operador_a`.
2. Mostrar la consulta: «Página 1 de 2 · 22 registros encontrados» y la etiqueta Local.
3. **Siguiente** › página 2 › al final aparece `INSTR-A` con la etiqueta Oficial.
4. Abrir `INSTR-A`: es el ejemplo del HDU (F8 = 0,52277431 · F9 = 0,17400052 · F11 = 0,30322517 ·
   F25 = 0,19335488 · F30 = 0,04294924; suma 8–19 = 1,00000000).
5. Volver › **Ejercicio** 2020 › **Buscar** › «No se encontraron registros para los filtros
   seleccionados.» › **Limpiar filtros**.
6. **Cerrar sesión** › confirmar › «Sesión cerrada.».

Para mostrar que no se ve otro corredor (404), con la app abierta y la sesión iniciada, en una
terminal (el id es el que escribió `datos_demo.py`; `adb` está en
`%LOCALAPPDATA%\Android\Sdk\platform-tools`):

```powershell
adb shell am start -n cl.inacap.nuam/.ui.DetalleActivity --el id <id>
```

La app responde «Calificación no encontrada». Este acceso directo solo existe en la versión de
depuración.

## Si no conecta

| Lo que se ve | Causa probable | Qué hacer |
|---|---|---|
| «No se pudo conectar con el servidor…» | Django no está corriendo, o en otro puerto | Revisar la terminal del paso 1 (`127.0.0.1:8000`) |
| Lo mismo, con Django corriendo | Se negó el permiso de dispositivos cercanos | Ajustes del emulador › Apps › NUAM (prototipo) › Permisos › Dispositivos cercanos › Permitir. O desinstalar la app y volver a Run |
| «El servidor respondió con un error (400)…» | Falta `10.0.2.2` en `DJANGO_ALLOWED_HOSTS` (la terminal de Django dice `DisallowedHost`) | Detener Django y levantarlo con el comando del paso 1 |
| «Acceso bloqueado temporalmente…» | 5 claves incorrectas seguidas con la misma cuenta | `python manage.py axes_reset` (o esperar 15 minutos) |
| «Su sesión venció. Ingrese otra vez.» | El token dura 1 hora, igual que la sesión de la web | Ingresar de nuevo |
| Una pantalla de Google («Sign in with ease») tapa la app | Asistente de los servicios de Google del emulador | **Skip** |

Para ver la causa exacta de un error de red: en Android Studio, **Logcat** con el filtro `NUAM`.
La app escribe ahí solo el tipo de error, nunca el token ni la clave.

## Pruebas y compilación por consola

Desde `app-android/`, con el JDK de Android Studio (`JAVA_HOME` apuntando a su carpeta `jbr`):

```powershell
.\gradlew.bat assembleDebug testDebugUnitTest
```

Las pruebas unitarias (`app/src/test/`) leen respuestas reales de la API guardadas en
`app/src/test/resources/`, comprueban que los factores se lean con `BigDecimal` y que se muestren
con coma y 8 decimales.

La versión release solo acepta HTTPS y no tiene servidor todavía (pendiente). Se compila con la
URL del servidor de pruebas, nunca la EC2 de la entrega:

```powershell
.\gradlew.bat assembleRelease -PNUAM_API_URL=https://<servidor-de-pruebas>/api/v1/
```
