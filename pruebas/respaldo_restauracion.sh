#!/usr/bin/env bash
# PT-09 · Respaldo y restauración en una base aislada, con comparación.
# Uso: PGHOST=127.0.0.1 PGPORT=5432 PGUSER=nuam_app PGPASSWORD=... bash pruebas/respaldo_restauracion.sh nuam
# Requiere pg_dump, pg_restore, createdb, dropdb y psql (PostgreSQL 16) en el PATH.
set -euo pipefail
ORIGEN="${1:?Indique la base de origen}"
COPIA="${ORIGEN}_restaurada"
ARCHIVO="$(mktemp -d)/${ORIGEN}.dump"
SALIDA="$(dirname "$0")/evidencia/PT-09.txt"
mkdir -p "$(dirname "$SALIDA")"

CONSULTA="select 'calificaciones', count(*)::text from core_qualification
union all select 'calificaciones vigentes', count(*)::text from core_qualification where active
union all select 'factores', count(*)::text from core_factor
union all select 'suma de factores', sum(value)::text from core_factor
union all select 'eventos de auditoría', count(*)::text from core_auditevent
union all select 'cargas CSV', count(*)::text from core_cargaarchivo
union all select 'usuarios', count(*)::text from core_user
union all select 'huella de llaves y factores', md5(string_agg(q.id::text || q.instrument || q.sequence::text || f.position::text || f.value::text, ',' order by q.id, f.position))
  from core_qualification q join core_factor f on f.qualification_id = q.id
order by 1;"

inicio=$(date +%s)
pg_dump -Fc -f "$ARCHIVO" "$ORIGEN"
dropdb --if-exists "$COPIA"
createdb "$COPIA"
pg_restore --no-owner -d "$COPIA" "$ARCHIVO"
fin=$(date +%s)

psql -d "$ORIGEN" -tA -F ' = ' -c "$CONSULTA" > /tmp/pt09_origen.txt
psql -d "$COPIA" -tA -F ' = ' -c "$CONSULTA" > /tmp/pt09_copia.txt
{
  echo "PT-09 · Respaldo de «$ORIGEN» y restauración en «$COPIA» ($(date '+%d-%m-%Y %H:%M:%S'))"
  echo "Archivo de respaldo: $(du -h "$ARCHIVO" | cut -f1) · respaldo + restauración: $((fin - inicio)) s"
  echo
  echo "Origen:"; cat /tmp/pt09_origen.txt
  echo
  echo "Copia restaurada:"; cat /tmp/pt09_copia.txt
  echo
  if diff -q /tmp/pt09_origen.txt /tmp/pt09_copia.txt > /dev/null; then
    echo "Resultado: las cantidades, la suma de factores y la huella de llaves coinciden."
  else
    echo "Resultado: HAY DIFERENCIAS entre origen y copia."; diff /tmp/pt09_origen.txt /tmp/pt09_copia.txt || true
  fi
} | tee "$SALIDA"
dropdb "$COPIA"
rm -f "$ARCHIVO" /tmp/pt09_origen.txt /tmp/pt09_copia.txt
