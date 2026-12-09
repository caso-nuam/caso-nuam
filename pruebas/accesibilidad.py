"""PA-02 · Accesibilidad (NUAM-43): auditoría WCAG 2.1 A/AA con axe-core y
recorrido con teclado sobre las pantallas de NUAM.

Requisitos: la aplicación corriendo sobre una base recién recreada con
`seed_demo`, Playwright para Python y axe-core (`npm install axe-core@4`).

    python pruebas/accesibilidad.py --url http://127.0.0.1:8000 --clave "<clave>" \
        --axe node_modules/axe-core/axe.min.js

Guarda pruebas/evidencia/PA-02.json (hallazgos por pantalla) y capturas del
foco visible. Termina con código 1 si alguna pantalla tiene hallazgos.
"""

import argparse
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent
EVIDENCIA = RAIZ / "evidencia"
REGLAS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"]


def main() -> int:
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument("--url", default="http://127.0.0.1:8000")
    argumentos.add_argument("--clave", required=True)
    argumentos.add_argument("--axe", required=True, help="ruta a axe.min.js")
    a = argumentos.parse_args()
    axe = Path(a.axe).read_text(encoding="utf-8")
    url = a.url.rstrip("/")
    hallazgos: dict[str, list] = {}

    def auditar(page, nombre):
        page.add_script_tag(content=axe)
        violaciones = page.evaluate(
            "async (reglas) => (await axe.run(document, {runOnly: {type: 'tag', values: reglas}})).violations",
            REGLAS,
        )
        hallazgos[nombre] = [
            {
                "regla": v["id"],
                "impacto": v["impact"],
                "ayuda": v["help"],
                "elementos": [n["target"] for n in v["nodes"]],
            }
            for v in violaciones
        ]

    def entrar(page, usuario):
        page.goto(f"{url}/login/")
        page.fill("#id_username", usuario)
        page.fill("#id_password", a.clave)
        page.click("button[type=submit]")

    with sync_playwright() as p:
        navegador = p.chromium.launch()
        page = navegador.new_page(viewport={"width": 1280, "height": 800})
        page.goto(f"{url}/login/")
        auditar(page, "Inicio de sesión")
        entrar(page, "operador_a")
        auditar(page, "Inicio")

        # Recorrido con teclado: el primer Tab muestra «Saltar al contenido».
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.textContent") == "Saltar al contenido"
        page.screenshot(path=EVIDENCIA / "PA-02a.png")

        page.goto(f"{url}/carga/")
        auditar(page, "Carga CSV")
        page.set_input_files("input[type=file]", str(RAIZ / "carga_valida_nuam.csv"))
        page.click("text=Validar y ver vista previa")
        auditar(page, "Vista previa de carga válida")
        page.click("button:has-text('Grabar')")
        page.goto(f"{url}/carga/")
        page.set_input_files("input[type=file]", str(RAIZ / "carga_masiva_prueba_nuam.csv"))
        page.click("text=Validar y ver vista previa")
        auditar(page, "Carga rechazada con errores")
        page.goto(f"{url}/calificaciones/")
        auditar(page, "Mantenedor")
        href = page.locator("table tbody a").first.get_attribute("href")
        page.goto(f"{url}/calificaciones/?ejercicio=2030")
        auditar(page, "Mantenedor sin resultados")
        page.goto(f"{url}{href}")
        auditar(page, "Detalle")
        page.goto(f"{url}{href}modificar/")
        auditar(page, "Modificar")
        page.goto(f"{url}{href}eliminar/")
        auditar(page, "Eliminar")
        page.goto(f"{url}/ingreso/")
        auditar(page, "Ingreso guiado")

        # Pestañas Montos / Factores: el foco se ve al llegar con Tab y se cambia con flechas.
        page.focus("input[name=modo][value=montos]")
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Tab")
        page.keyboard.press("ArrowRight")
        assert page.is_checked("input[name=modo][value=factores]")
        page.locator(".pestanas").screenshot(path=EVIDENCIA / "PA-02b.png")

        # Error de monto: el campo queda marcado y enlazado al mensaje.
        page.keyboard.press("ArrowLeft")
        page.fill("#id_fiscal_year", "2026")
        page.fill("#id_instrument", "ACCESIBLE")
        page.fill("#id_payment_date", "2026-06-30")
        page.fill("#id_sequence", "10050")
        page.fill("#monto_8", "100")
        page.evaluate("document.querySelector('#monto_9').removeAttribute('pattern')")
        page.fill("#monto_9", "10,123")
        page.click("button[value=calcular]:visible")
        assert page.get_attribute("#monto_9", "aria-invalid") == "true"
        auditar(page, "Ingreso con error de monto")
        page.screenshot(path=EVIDENCIA / "PA-02c.png", full_page=False)

        page.context.clear_cookies()
        entrar(page, "auditor_a")
        page.goto(f"{url}/historial/")
        auditar(page, "Auditoría")
        page.locator("table a").first.click()
        auditar(page, "Evento del log")
        navegador.close()

    (EVIDENCIA / "PA-02.json").write_text(json.dumps(hallazgos, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(len(v) for v in hallazgos.values())
    for pantalla, lista in hallazgos.items():
        print(f"{pantalla}: {len(lista)} hallazgos" + "".join(f"\n  - {h['regla']} ({h['impacto']})" for h in lista))
    print(f"\n{len(hallazgos)} pantallas auditadas, {total} hallazgos")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
