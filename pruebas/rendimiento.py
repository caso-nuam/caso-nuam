"""PT-11 · Rendimiento con las metas del plan de la U2 (informe EVA 2).

  carga     Genera un CSV de N filas de montos válidas (ficticias), lo sube y
            confirma por HTTP, y mide el tiempo. Meta: 1.000 filas ≤ 30 s.
  consulta  Mide la grilla /calificaciones/ con usuarios concurrentes.
            Meta: p95 ≤ 2 s con 10.000 calificaciones y 20 usuarios.

Uso:
    python pruebas/rendimiento.py carga --url http://127.0.0.1:8000 --clave "<clave>" --filas 1000
    python pruebas/rendimiento.py consulta --url http://127.0.0.1:8000 --clave "<clave>" --usuarios 20 --peticiones 25

Solo usa la biblioteca estándar y `requests`. Escribe el resultado en
pruebas/evidencia/PR-01.txt o PR-02.txt.
"""

import argparse
import random
import re
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import requests

EVIDENCIA = Path(__file__).resolve().parent / "evidencia"
ENCABEZADO = (
    "tipo_carga;ejercicio;mercado;instrumento;fecha_pago;secuencia;numero_dividendo;"
    "valor_historico;descripcion;" + ";".join(f"c{c}" for c in range(8, 38))
)
OCHO = Decimal("0.00000001")


def sesion(url, usuario, clave):
    s = requests.Session()
    s.get(f"{url}/login/")
    r = s.post(
        f"{url}/login/",
        data={"username": usuario, "password": clave, "csrfmiddlewaretoken": s.cookies["csrftoken"]},
        headers={"Referer": url},
    )
    r.raise_for_status()
    if "sessionid" not in s.cookies:
        raise SystemExit("No se pudo iniciar sesión")
    return s


def fila_valida(rng, i):
    """Montos ficticios cuya suma de factores 8 a 19, redondeada, no supera 1."""
    while True:
        montos = {c: 0 for c in range(8, 38)}
        for c in rng.sample(range(8, 20), 3):
            montos[c] = rng.randint(1_000_000, 300_000_000)
        montos[rng.randint(20, 37)] = rng.randint(100_000, 50_000_000)
        divisor = sum(montos[c] for c in range(8, 20))
        suma = sum((Decimal(montos[c]) / divisor).quantize(OCHO, ROUND_HALF_UP) for c in range(8, 20))
        if suma <= 1:
            break
    celdas = [
        "MONTOS",
        "2026",
        rng.choice(["ACN", "CFI", "FM"]),
        f"PERF-{i:05d}",
        "30-06-2026",
        str(20000 + i),
        "1",
        "0",
        "Fila ficticia de rendimiento",
    ]
    return ";".join(celdas + [str(montos[c]) for c in range(8, 38)])


def carga(args):
    rng = random.Random(2026)  # noqa: S311 - datos ficticios reproducibles, no criptografía
    contenido = "\n".join([ENCABEZADO] + [fila_valida(rng, i) for i in range(args.filas)]) + "\n"
    s = sesion(args.url, "operador_a", args.clave)
    t0 = time.perf_counter()
    r = s.post(
        f"{args.url}/carga/",
        files={"archivo": (f"rendimiento_{args.filas}.csv", contenido.encode(), "text/csv")},
        data={"csrfmiddlewaretoken": s.cookies["csrftoken"]},
        headers={"Referer": args.url},
    )
    t1 = time.perf_counter()
    destino = r.url
    validas = re.search(r"Filas válidas</div><div class=\"kpi-valor\">(\d+)", r.text)
    r2 = s.post(destino, data={"csrfmiddlewaretoken": s.cookies["csrftoken"]}, headers={"Referer": destino})
    t2 = time.perf_counter()
    resumen = re.search(r"Carga confirmada: ([^<]+)", r2.text)
    texto = (
        f"PT-11a · Carga de {args.filas} filas por HTTP ({len(contenido.encode()) // 1024} KB)\n"
        f"Validación y vista previa: {t1 - t0:.2f} s (filas válidas: {validas.group(1) if validas else '¿?'})\n"
        f"Confirmación (grabado en una transacción): {t2 - t1:.2f} s\n"
        f"Total: {t2 - t0:.2f} s · meta de la U2: ≤ 30 s\n"
        f"Resultado de la aplicación: {resumen.group(1).strip() if resumen else r2.status_code}\n"
    )
    print(texto)
    (EVIDENCIA / "PR-01.txt").write_text(texto, encoding="utf-8")


def consulta(args):
    sesiones = [sesion(args.url, u, args.clave) for u in ("operador_a", "consultor_a", "operador_b")]
    paginas = [1, 2, 10, 50, 100, 200]

    def una(i):
        s = sesiones[i % len(sesiones)]
        t0 = time.perf_counter()
        r = s.get(f"{args.url}/calificaciones/", params={"page": paginas[i % len(paginas)]})
        return time.perf_counter() - t0, r.status_code

    total = args.usuarios * args.peticiones
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.usuarios) as ex:
        res = list(ex.map(una, range(total)))
    duracion = time.perf_counter() - t0
    tiempos = sorted(t for t, _ in res)
    errores = sum(1 for _, c in res if c != 200)
    p95 = tiempos[int(len(tiempos) * 0.95) - 1]
    texto = (
        f"PT-11b · Grilla /calificaciones/ con {args.usuarios} usuarios concurrentes, {total} peticiones\n"
        f"Mediana: {statistics.median(tiempos):.3f} s · p95: {p95:.3f} s · máximo: {tiempos[-1]:.3f} s\n"
        f"Errores (HTTP distinto de 200): {errores} de {total} ({100 * errores / total:.1f} %)\n"
        f"Duración de la prueba: {duracion:.1f} s · meta de la U2: p95 ≤ 2 s y error < 1 %\n"
    )
    print(texto)
    (EVIDENCIA / "PR-02.txt").write_text(texto, encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("modo", choices=["carga", "consulta"])
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--clave", required=True)
    ap.add_argument("--filas", type=int, default=1000)
    ap.add_argument("--usuarios", type=int, default=20)
    ap.add_argument("--peticiones", type=int, default=25)
    a = ap.parse_args()
    EVIDENCIA.mkdir(exist_ok=True)
    (carga if a.modo == "carga" else consulta)(a)
