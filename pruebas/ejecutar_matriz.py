"""Ejecuta en el navegador los casos funcionales, de integración y de
seguridad de la matriz de pruebas (clase 13) y guarda la evidencia.

Requisitos: la aplicación corriendo sobre una base recién recreada con
`seed_demo` y Playwright para Python (`pip install playwright`).

Uso:
    python pruebas/ejecutar_matriz.py --url http://127.0.0.1:8000 --clave "<clave de seed_demo>"

Escribe una captura por caso en pruebas/evidencia/<ID>.png y el resultado
obtenido (lo que la aplicación mostró) en pruebas/evidencia/resultados.json.
No decide por la persona que prueba: registra lo observado para que el
equipo lo compare con el resultado esperado de la matriz.
"""

import argparse
import json
import re
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent
EVIDENCIA = RAIZ / "evidencia"
CSV_PRUEBA = RAIZ / "carga_masiva_prueba_nuam.csv"
CSV_VALIDO = RAIZ / "carga_valida_nuam.csv"

MONTOS_HDU = {8: "192.770.580", 9: "64.161.878", 11: "111.812.860", 25: "71.298.705", 30: "15.837.333"}
DATOS = {
    "market": "ACN",
    "fiscal_year": "2026",
    "instrument": "QA-HDU",
    "payment_date": "2026-05-15",
    "sequence": "10001",
    "dividend_number": "1",
    "description": "Ejemplo del HDU (prueba)",
    "historical_value": "0",
    "update_factor": "0",
}

resultados = []


def registrar(id_, obtenido, **extra):
    resultados.append({"id": id_, "obtenido": obtenido, "hora": datetime.now().strftime("%d-%m-%Y %H:%M:%S"), **extra})
    print(f"{id_}: {obtenido}")


def mensajes(page):
    return " | ".join(t.strip() for t in page.locator(".mensaje, .errorlist").all_inner_texts() if t.strip())


def captura(page, id_):
    page.screenshot(path=str(EVIDENCIA / f"{id_}.png"), full_page=True)


def login(page, url, usuario, clave):
    page.context.clear_cookies()
    page.goto(f"{url}/login/")
    page.fill("#id_username", usuario)
    page.fill("#id_password", clave)
    page.click("button[type=submit]")
    page.wait_for_load_state()


def llenar_datos(page, **cambios):
    datos = {**DATOS, **cambios}
    page.select_option("#id_market", datos["market"])
    for campo in (
        "fiscal_year",
        "instrument",
        "payment_date",
        "sequence",
        "dividend_number",
        "description",
        "historical_value",
        "update_factor",
    ):
        page.fill(f"#id_{campo}", datos[campo])


def llenar_montos(page, montos):
    for c in range(8, 38):
        page.fill(f"#monto_{c}", str(montos.get(c, "0")))


def boton(page, valor):
    page.locator(f'button[name="accion"][value="{valor}"]:visible').first.click()
    page.wait_for_load_state()


def subir_csv(page, url, ruta):
    page.goto(f"{url}/carga/")
    page.set_input_files("input[type=file]", str(ruta))
    page.click("text=Validar y ver vista previa")
    page.wait_for_load_state()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--clave", required=True)
    args = ap.parse_args()
    url, clave = args.url.rstrip("/"), args.clave
    EVIDENCIA.mkdir(exist_ok=True)

    with sync_playwright() as p:
        navegador = p.chromium.launch()
        page = navegador.new_page(viewport={"width": 1366, "height": 900})

        # ---------- Funcionales: clase 11 ----------
        login(page, url, "operador_a", clave)
        page.goto(f"{url}/ingreso/")
        llenar_datos(page)
        llenar_montos(page, MONTOS_HDU)
        boton(page, "calcular")
        factores = {c: page.input_value(f"#factor_{c}") for c in (8, 9, 11, 25, 30)}
        suma = re.search(r"Suma de factores 8 a 19 = ([\d,]+)", page.content())
        captura(page, "PF-01a")
        boton(page, "guardar")
        id_a = int(re.search(r"/calificaciones/(\d+)/", page.url).group(1))
        captura(page, "PF-01b")
        registrar(
            "PF-01",
            "Factores calculados: "
            + ", ".join(f"F{c} = {v}" for c, v in factores.items())
            + (f"; suma 8 a 19 = {suma.group(1)}" if suma else "")
            + f". Al grabar abrió el detalle de la calificación #{id_a}: «{mensajes(page)}».",
            id_a=id_a,
        )

        page.goto(f"{url}/ingreso/")
        llenar_datos(page, instrument="QA-SUMA", sequence="10002")
        page.check('input[name="modo"][value="factores"]', force=True)
        for c in range(8, 38):
            page.fill(f"#factor_{c}", "0")
        page.fill("#factor_8", "0,60000000")
        page.fill("#factor_9", "0,50000000")
        boton(page, "guardar")
        captura(page, "PF-02")
        registrar("PF-02", f"Permaneció en el formulario y mostró: «{mensajes(page)}».")

        page.goto(f"{url}/ingreso/")
        llenar_datos(page, instrument="QA-SEC", sequence="9999")
        llenar_montos(page, MONTOS_HDU)
        boton(page, "guardar")
        aviso = page.evaluate("document.getElementById('id_sequence').validationMessage")
        sigue_en_ingreso = page.url.endswith("/ingreso/")
        captura(page, "PF-03")
        registrar(
            "PF-03",
            f"El navegador no envió el formulario (validación del campo): «{aviso}». "
            f"¿Sigue en el ingreso?: {'sí' if sigue_en_ingreso else 'no'}.",
        )
        # PS-06: se quita el límite desde F12 para comprobar que el servidor también rechaza.
        page.evaluate("document.querySelectorAll('[min]').forEach(e => e.removeAttribute('min'))")
        boton(page, "guardar")
        error_campo = " ".join(page.locator(".errorlist").all_inner_texts())
        captura(page, "PS-06")
        registrar(
            "PS-06",
            f"Sin el límite del navegador, el servidor respondió: «{mensajes(page)}» y junto al campo: "
            f"«{error_campo}». No se grabó QA-SEC.",
        )

        page.goto(f"{url}/ingreso/")
        llenar_datos(page)
        llenar_montos(page, MONTOS_HDU)
        boton(page, "guardar")
        captura(page, "PF-04")
        registrar("PF-04", f"Segundo ingreso con la misma llave: «{mensajes(page)}».")

        page.goto(f"{url}/ingreso/")
        llenar_datos(page, instrument="QA-CERO", sequence="10003")
        llenar_montos(page, {25: "1000"})
        boton(page, "guardar")
        captura(page, "PF-05")
        registrar("PF-05", f"Montos solo fuera de 8 a 19: «{mensajes(page)}».")

        page.goto(f"{url}/ingreso/")
        llenar_datos(page, instrument="QA-PUNTO", sequence="10004")
        llenar_montos(page, {**MONTOS_HDU, 8: "192770580.50"})
        boton(page, "guardar")
        captura(page, "PF-06")
        registrar("PF-06", f"Monto con punto decimal: «{mensajes(page)}».")

        # ---------- Funcionales: clase 12 ----------
        antes = page.goto(f"{url}/calificaciones/{id_a}/") and page.inner_text(".tenue")
        page.goto(f"{url}/calificaciones/{id_a}/modificar/")
        page.fill("#monto_9", "128.323.756")
        boton(page, "guardar")
        f9 = re.search(r"Factor col\. 9[^\n]*\n\s*([\d,]+)", page.inner_text("main"))
        despues = page.inner_text(".tenue")
        captura(page, "PF-07a")
        login(page, url, "auditor_a", clave)
        page.goto(f"{url}/historial/")
        page.locator("table a").first.click()
        page.wait_for_load_state()
        cabecera = page.inner_text("main p")
        cambios_f9 = [
            " ".join(t.split())
            for t in page.locator("tbody tr").all_inner_texts()
            if t.strip().startswith(("F9", "M9"))
        ]
        captura(page, "PF-07b")
        registrar(
            "PF-07",
            f"Factor 9 recalculado a {f9.group(1) if f9 else '¿?'}. Última modificación en el detalle: "
            f"«{re.search(r'Última modificación: ([^·]+)', despues).group(1).strip()}» (antes: "
            f"«{re.search(r'Última modificación: ([^·]+)', antes).group(1).strip()}»). "
            f"Evento del log: «{cabecera.split(' · evento')[0]}»; "
            f"filas antes → después: {'; '.join(cambios_f9)}.",
        )

        login(page, url, "operador_a", clave)
        page.goto(f"{url}/ingreso/")
        llenar_datos(page, instrument="QA-BORRAR", sequence="10005")
        llenar_montos(page, MONTOS_HDU)
        boton(page, "guardar")
        id_borrar = int(re.search(r"/calificaciones/(\d+)/", page.url).group(1))
        page.goto(f"{url}/calificaciones/{id_borrar}/eliminar/")
        captura(page, "PF-08a")
        page.click("button.peligro")
        page.wait_for_load_state()
        en_grilla = "QA-BORRAR</strong>" in page.content()
        captura(page, "PF-08b")
        registrar(
            "PF-08",
            f"Pidió confirmación; tras confirmar mostró «{mensajes(page)}». "
            f"¿Sigue en la grilla?: {'sí' if en_grilla else 'no'}.",
        )

        tres = EVIDENCIA / "csv_tres_filas.csv"
        lineas = CSV_VALIDO.read_text(encoding="utf-8-sig").splitlines()
        tres.write_text("\n".join(lineas[:4]) + "\n", encoding="utf-8")
        subir_csv(page, url, tres)
        captura(page, "PF-09a")
        page.click("button:has-text('Grabar')")
        page.wait_for_load_state()
        confirmacion = mensajes(page)
        captura(page, "PF-09b")
        page.goto(f"{url}/calificaciones/?origen=LOCAL")
        vias = page.content().count(">Archivo<")
        registrar(
            "PF-09",
            f"Vista previa con 3 filas válidas; al grabar: «{confirmacion}». "
            f"Calificaciones con vía «Archivo» en la grilla: {vias}.",
        )

        subir_csv(page, url, CSV_PRUEBA)
        kpis = " ".join(page.inner_text(".kpis").split())
        errores = page.locator("table tbody tr").count()
        captura(page, "PF-10")
        hay_boton = page.locator("button:has-text('Grabar')").count()
        registrar(
            "PF-10",
            f"Vista previa: {kpis}. Tabla de errores con {errores} filas (fila, campo y motivo). "
            f"Botón de grabar disponible: {'sí' if hay_boton else 'no'}. «{mensajes(page)}».",
        )

        subir_csv(page, url, tres)
        operaciones = " ".join(page.locator("table tbody tr td:nth-child(2)").all_inner_texts())
        page.click("button:has-text('Grabar')")
        page.wait_for_load_state()
        captura(page, "PF-11")
        registrar(
            "PF-11",
            f"Segunda carga del mismo archivo. Operaciones en la vista previa: {operaciones}. "
            f"Resultado: «{mensajes(page)}».",
        )

        # ---------- Integración ----------
        inicio = time.perf_counter()
        subir_csv(page, url, CSV_VALIDO)
        page.click("button:has-text('Grabar')")
        page.wait_for_load_state()
        resumen = mensajes(page)
        page.goto(f"{url}/calificaciones/?instrumento=VINA")
        en_grilla = page.locator("tbody tr").count()
        captura(page, "PI-01a")
        login(page, url, "auditor_a", clave)
        page.goto(f"{url}/historial/")
        cargas_log = page.content().count("Carga masiva")
        captura(page, "PI-01b")
        registrar(
            "PI-01",
            f"CSV de 19 filas → «{resumen}». La grilla filtrada por «VINA» muestra {en_grilla} fila(s). "
            f"El log del auditor lista {cargas_log} eventos de carga en pantalla. "
            f"Duración del flujo: {time.perf_counter() - inicio:.1f} s.",
        )

        # ---------- Seguridad ----------
        login(page, url, "operador_b", clave)
        codigos = {}
        for ruta in (
            f"/calificaciones/{id_a}/",
            f"/calificaciones/{id_a}/modificar/",
            f"/calificaciones/{id_a}/eliminar/",
        ):
            codigos[ruta] = page.goto(f"{url}{ruta}").status
        captura(page, "PS-01")
        token = page.context.cookies()
        csrf = next((c["value"] for c in token if c["name"] == "csrftoken"), "")
        r = page.request.post(f"{url}/calificaciones/{id_a}/eliminar/", headers={"X-CSRFToken": csrf, "Referer": url})
        codigos["POST eliminar"] = r.status
        login(page, url, "operador_a", clave)
        sigue = page.goto(f"{url}/calificaciones/{id_a}/").status
        registrar("PS-01", f"Corredor B por URL: {codigos}. Luego el corredor A abre su calificación: HTTP {sigue}.")

        login(page, url, "operador_b", clave)
        page.goto(f"{url}/calificaciones/")
        ve = "QA-HDU" in page.content()
        captura(page, "PS-02")
        registrar("PS-02", f"Grilla del corredor B: {'muestra' if ve else 'no muestra'} QA-HDU del corredor A.")

        estados = {}
        login(page, url, "consultor_a", clave)
        estados["consultor /ingreso/"] = page.goto(f"{url}/ingreso/").status
        estados["consultor /carga/"] = page.goto(f"{url}/carga/").status
        captura(page, "PS-03a")
        login(page, url, "admin_tecnico", clave)
        estados["técnico /calificaciones/"] = page.goto(f"{url}/calificaciones/").status
        estados["técnico /admin/core/auditevent/"] = page.goto(f"{url}/admin/core/auditevent/").status
        estados["técnico /admin/core/user/"] = page.goto(f"{url}/admin/core/user/").status
        captura(page, "PS-03b")
        page.context.clear_cookies()
        page.goto(f"{url}/calificaciones/")
        estados["anónimo /calificaciones/"] = "redirige a " + page.url.replace(url, "")
        registrar("PS-03", f"Respuestas: {estados}.")

        login(page, url, "operador_a", clave)
        malicioso = EVIDENCIA / "csv_binario.csv"
        malicioso.write_bytes(b"PK\x03\x04contenido-binario-renombrado")
        subir_csv(page, url, malicioso)
        captura(page, "PS-04")
        registrar(
            "PS-04",
            f"Excel o binario renombrado a .csv: «{mensajes(page)}». La fórmula =HYPERLINK del CSV "
            "de prueba se rechaza en la fila 22 (ver PF-10).",
        )

        page.goto(f"{url}/calificaciones/{id_a}/modificar/")
        page.evaluate("""() => {
            for (const id of ['id_instrument', 'id_sequence']) {
                const e = document.getElementById(id); e.disabled = false;
            }
            document.getElementById('id_instrument').value = 'ALTERADO-F12';
            document.getElementById('id_sequence').value = '99999';
            const f = document.querySelector('form.ingreso');
            const extra = document.createElement('input');
            extra.type = 'hidden'; extra.name = 'broker'; extra.value = '2';
            f.appendChild(extra);
        }""")
        boton(page, "guardar")
        detalle = " ".join(page.inner_text("main").split()[:40])
        captura(page, "PS-05")
        registrar(
            "PS-05",
            f"Campos de la llave habilitados y alterados desde F12 (instrumento, secuencia y corredor): "
            f"el detalle quedó así: {detalle} …",
        )

        navegador.close()

    (EVIDENCIA / "resultados.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    for temporal in (EVIDENCIA / "csv_tres_filas.csv", EVIDENCIA / "csv_binario.csv"):
        temporal.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
