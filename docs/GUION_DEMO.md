# Guion de la demostración · EVA 3

Recorre las historias Must con datos ficticios. Cada integrante presenta una parte. Cronometrar el ensayo y
ajustar al tiempo que indique el docente.

## Antes de empezar

- Equipo cargado y aplicación instalada con el README; base recreada con `seed_demo` y la clave acordada.
- `pruebas/carga_masiva_prueba_nuam.csv` y `pruebas/carga_valida_nuam.csv` a mano.
- Repositorio abierto en GitHub en la etiqueta `v1.0-eva3`.
- **Plan B:** capturas de `pruebas/evidencia/` (una por caso de la matriz) o un video grabado del ensayo.

## Recorrido

| # | Paso | Qué se muestra | Datos | Presenta |
|---|---|---|---|---|
| 1 | Login como corredor A | Inicio de sesión y menú según el rol | `operador_a` | [PENDIENTE: asignar] |
| 2 | Búsqueda en el mantenedor | Filtros por mercado, origen, ejercicio e instrumento; grilla con F8 a F37, columnas fijas, etiqueta Oficial/Local; mensaje sin resultados | Ejercicio 2026, instrumento «INSTR» | [PENDIENTE: asignar] |
| 3 | Ingreso del ejemplo del HDU | Paso 1 datos; paso 2 montos 192.770.580, 64.161.878, 111.812.860, 71.298.705 y 15.837.333 en las columnas 8, 9, 11, 25 y 30; «Calcular factores»; paso 3 con 0,52277431, 0,17400052, 0,30322517, 0,19335488, 0,04294924 y suma 1,00000000; «Grabar» | Secuencia 10001, fecha 15-05-2026 | [PENDIENTE: asignar] |
| 4 | Modificar y ver el log | Cambiar el monto de la columna 9 y grabar; entrar como `auditor_a` y abrir el evento con el valor anterior y el nuevo | Monto 9 = 128.323.756 | [PENDIENTE: asignar] |
| 5 | Carga de un CSV con errores | Vista previa con 14 filas con error (fila, campo y motivo) y lote rechazado; luego `carga_valida_nuam.csv` grabado y su recarga sin duplicados | Los dos CSV de `pruebas/` | [PENDIENTE: asignar] |
| 6 | Login como corredor B | No ve las locales de A en la grilla; al abrir por URL el ID de A recibe 404 | `operador_b` | [PENDIENTE: asignar] |

## Preguntas que todos deben poder responder

- Cómo se calcula un factor y por qué se usa `Decimal` con ROUND_HALF_UP a 8 decimales (`core/calculo.py`).
- Cómo se evita que un corredor vea o cambie datos de otro (`core/access.py`: filtro por el corredor de la
  sesión y 404 ante un ID ajeno).
- Qué pasa con un CSV que trae una fila inválida (`core/carga_csv.py`: el lote completo se rechaza).
- Dónde queda el log y por qué se usa un outbox antes de MongoDB Atlas (`core/audit.py`).
- Qué defectos conocidos hay y por qué no se corrigieron antes de la EVA 3 (`pruebas/DEFECTOS.md`).
