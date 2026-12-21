# Plan de mejoras · NUAM (trabajo futuro)

Registro de las mejoras propuestas para después de la EVA 3. Nada de lo que aparece aquí está implementado.
Solo se registra lo comprobado; lo demás va marcado «pendiente».

---

## Consulta de instrumentos financieros vinculada a las calificaciones

| Dato | Valor |
|---|---|
| Fecha de registro | 21-12-2026 |
| Estado | Propuesta, no implementada. Fuera del alcance de la EVA 3 |
| Clave Jira | [NUAM-65](https://maurovaldiviac.atlassian.net/browse/NUAM-65) (To Do) |
| Mockup | Pendiente |

### Descripción

Incorporar a NUAM un buscador de instrumentos financieros (por nemotécnico o nombre) que muestre una ficha
del instrumento y las calificaciones tributarias asociadas a sus dividendos, para facilitar la preparación de
la Declaración Jurada 1948.

### Alcance por etapas

1. Buscador de instrumentos y ficha informativa dentro de NUAM, con los datos que el corredor ya administra.
2. Enriquecer la ficha con información del instrumento (emisor, tipo, moneda) obtenida de una API oficial de
   la bolsa o de un proveedor autorizado.
3. Vista regional: relacionar los instrumentos de las bolsas que integra NUAM —Santiago (Chile), Colombia y
   Lima (Perú)— para que cada corredor consulte los valores tributarios según el país.

### Consideración clave

El precio o la información de mercado de un instrumento **no** determina su calificación tributaria. La
calificación proviene siempre de fuentes tributarias oficiales y de los registros del corredor; la API
aportaría solo el contexto del instrumento, no la calificación.

### Fuente candidata

Se evaluó la API pública de la Bolsa de Santiago (`api-braindata.bolsadesantiago.com`) como posible fuente.
Antes de integrarla habría que revisar sus condiciones de uso y si permite el consumo que NUAM necesita.
Revisión de condiciones de uso: pendiente.

### Evidencia

Mockup de la pantalla propuesta: pendiente. Cuando se agregue, será un mockup y no una pantalla implementada.
