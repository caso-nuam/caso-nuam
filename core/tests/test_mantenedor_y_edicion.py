"""Casos de la clase 11 (mantenedor e ingreso) y de la clase 12 (modificar,
eliminar y log). Los números de caso siguen las láminas de cada clase."""

from datetime import date
from decimal import Decimal

from django.urls import reverse

from core.calculo import FactorError, calcular_factores, formato, redondear
from core.models import AuditEvent, Qualification

from .base import CLAVE, MONTOS_HDU, Escenario
from .test_ingreso_y_modelo import datos_basicos


class Clase11Mantenedor(Escenario):
    def setUp(self):
        self.client.login(username="operador_a", password=CLAVE)

    def test_grilla_muestra_los_30_factores_con_coma_y_8_decimales(self):
        respuesta = self.client.get(reverse("calificaciones"))
        self.assertContains(respuesta, '<th class="numero">F37</th>', html=False)
        self.assertContains(respuesta, "0,52277431")
        self.assertContains(respuesta, "1,00000000")

    def test_sin_resultados_muestra_mensaje(self):
        respuesta = self.client.get(reverse("calificaciones"), {"ejercicio": "2030"})
        self.assertContains(respuesta, "No se encontraron registros para los filtros seleccionados")

    def test_filtro_alterado_en_la_url_no_amplia_la_consulta(self):
        respuesta = self.client.get(reverse("calificaciones"), {"mercado": "BONOS"})
        self.assertContains(respuesta, "No se encontraron registros")
        self.assertNotContains(respuesta, "INSTR-A</strong>")

    def test_caso_2_suma_mayor_a_1_no_graba_e_informa_la_suma(self):
        datos = datos_basicos(accion="guardar", modo="factores")
        datos.update({f"factor_{c}": "0" for c in range(8, 38)})
        datos.update({"factor_8": "0,60000000", "factor_9": "0,50000000"})
        respuesta = self.client.post(reverse("ingreso"), datos)
        self.assertContains(respuesta, "1,10000000")
        self.assertFalse(Qualification.objects.filter(origin="LOCAL").exists())

    def test_caso_3_secuencia_9999_marca_el_campo(self):
        respuesta = self.client.post(reverse("ingreso"), datos_basicos(accion="guardar", sequence="9999"))
        self.assertContains(respuesta, "Debe ser mayor a 10.000")
        self.assertFalse(Qualification.objects.filter(origin="LOCAL").exists())

    def test_caso_5_aislamiento_b_no_ve_lo_de_a(self):
        self.client.post(reverse("ingreso"), datos_basicos(accion="guardar"))
        self.client.login(username="operador_b", password=CLAVE)
        self.assertNotContains(self.client.get(reverse("calificaciones")), "INSTR-NUEVO")

    def test_paso_3_respeta_el_ajuste_manual_de_factores(self):
        calculo = self.client.post(reverse("ingreso"), datos_basicos(accion="calcular"))
        firma = calculo.context["firma"]
        datos = datos_basicos(accion="guardar", firma=firma)
        factores = calcular_factores(MONTOS_HDU)
        datos.update({f"factor_{c}": formato(v) for c, v in factores.items()})
        datos["factor_30"] = "0,05000000"  # ajuste fuera de 8 a 19
        self.client.post(reverse("ingreso"), datos)
        local = Qualification.objects.get(origin="LOCAL")
        self.assertEqual(local.factors.get(position=30).value, Decimal("0.05000000"))

    def test_redondeo_que_lleva_la_suma_a_1_00000001_se_rechaza(self):
        # Fila 7 del CSV de prueba (VINA-VALLE 10006). Regla vigente: suma ≤ 1
        # sin ajustes silenciosos; queda por confirmar con el docente (clase 11).
        with self.assertRaisesMessage(FactorError, "1,00000001"):
            calcular_factores({12: 126616000, 14: 148849000, 16: 243806000, 19: 135466000})


class Clase12ModificarEliminar(Escenario):
    def setUp(self):
        self.client.login(username="operador_a", password=CLAVE)
        self.client.post(reverse("ingreso"), datos_basicos(accion="guardar"))
        self.local = Qualification.objects.get(origin="LOCAL")

    def _post_modificar(self, **extra):
        get = self.client.get(reverse("modificar", args=[self.local.pk]))
        datos = datos_basicos(accion="guardar", firma=get.context["firma"])
        datos.update({f"factor_{f.position}": formato(f.value) for f in self.local.factors.all()})
        datos.update(extra)
        return self.client.post(reverse("modificar", args=[self.local.pk]), datos)

    def test_caso_1_modificar_monto_9_recalcula_y_deja_antes_y_despues(self):
        antes = self.local.updated_at
        respuesta = self._post_modificar(monto_9="128323756")
        self.assertRedirects(respuesta, reverse("detalle", args=[self.local.pk]))
        self.local.refresh_from_db()
        esperado = calcular_factores({**MONTOS_HDU, 9: 128323756})
        self.assertEqual(self.local.factors.get(position=9).value, esperado[9])
        self.assertGreater(self.local.updated_at, antes)
        evento = AuditEvent.objects.get(action="MODIFICACION")
        self.assertEqual(evento.changes["antes"]["factores"]["9"], "0.17400052")
        self.assertEqual(evento.changes["despues"]["factores"]["9"], str(esperado[9]))

    def test_la_llave_no_cambia_al_modificar(self):
        self._post_modificar(instrument="OTRO", sequence="20000", description="Nueva descripción")
        self.local.refresh_from_db()
        self.assertEqual((self.local.instrument, self.local.sequence), ("INSTR-NUEVO", 10001))
        self.assertEqual(self.local.description, "Nueva descripción")

    def test_caso_2_otro_corredor_recibe_404_y_nada_cambia(self):
        self.client.login(username="operador_b", password=CLAVE)
        self.assertEqual(self.client.get(reverse("modificar", args=[self.local.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("eliminar", args=[self.local.pk])).status_code, 404)
        self.local.refresh_from_db()
        self.assertTrue(self.local.active)

    def test_la_oficial_no_se_modifica(self):
        self.assertEqual(self.client.get(reverse("modificar", args=[self.oficial.pk])).status_code, 404)

    def test_consultor_no_modifica(self):
        self.client.login(username="consultor_a", password=CLAVE)
        self.assertEqual(self.client.get(reverse("modificar", args=[self.local.pk])).status_code, 403)

    def test_caso_3_eliminar_con_confirmacion_y_post(self):
        confirmacion = self.client.get(reverse("eliminar", args=[self.local.pk]))
        self.assertContains(confirmacion, "¿Eliminar esta calificación local?")
        self.local.refresh_from_db()
        self.assertTrue(self.local.active)  # GET no elimina
        self.client.post(reverse("eliminar", args=[self.local.pk]))
        self.local.refresh_from_db()
        self.assertFalse(self.local.active)
        self.assertNotContains(self.client.get(reverse("calificaciones")), "<strong>INSTR-NUEVO</strong>")
        evento = AuditEvent.objects.get(action="ELIMINACION")
        self.assertTrue(evento.changes["antes"]["vigente"])
        self.assertFalse(evento.changes["despues"]["vigente"])

    def test_al_eliminar_el_ajuste_local_vuelve_la_oficial(self):
        ajuste = self.calificacion(self.a, Qualification.Origin.LOCAL, sequence=1)
        self.assertNotIn(self.oficial.pk, self._ids_visibles())
        self.client.post(reverse("eliminar", args=[ajuste.pk]))
        self.assertIn(self.oficial.pk, self._ids_visibles())

    def test_tras_eliminar_se_puede_volver_a_ingresar_la_misma_llave(self):
        self.client.post(reverse("eliminar", args=[self.local.pk]))
        self.client.post(reverse("ingreso"), datos_basicos(accion="guardar"))
        self.assertEqual(Qualification.objects.filter(origin="LOCAL", active=True).count(), 1)

    def test_el_log_es_solo_insercion(self):
        evento = AuditEvent.objects.first()
        evento.record_id = "otro"
        with self.assertRaises(PermissionError):
            evento.save()
        with self.assertRaises(PermissionError):
            evento.delete()

    def test_auditor_ve_antes_y_despues(self):
        self._post_modificar(description="Cambio auditado")
        evento = AuditEvent.objects.get(action="MODIFICACION")
        self.client.login(username="auditor_a", password=CLAVE)
        respuesta = self.client.get(reverse("evento", args=[evento.pk]))
        self.assertContains(respuesta, "Cambio auditado")
        self.assertContains(respuesta, "Dividendo ficticio")

    def _ids_visibles(self):
        from core.access import visible_qualifications

        return set(visible_qualifications(self.operador_a).values_list("pk", flat=True))


class FormatoDecimal(Escenario):
    def test_ingreso_con_punto_decimal_no_graba_y_pide_coma(self):
        self.client.login(username="operador_a", password=CLAVE)
        datos = datos_basicos(accion="guardar", monto_8="192770580.50")
        respuesta = self.client.post(reverse("ingreso"), datos)
        self.assertContains(respuesta, "Los decimales se escriben con coma")
        self.assertFalse(Qualification.objects.filter(origin="LOCAL").exists())


class D01MontoGrande(Escenario):
    """D-01: un monto de 20 dígitos daba error 500; ahora informa y no graba."""

    def test_ingreso_con_monto_de_20_digitos_responde_200_con_mensaje(self):
        from core.models import AuditEvent

        self.client.login(username="operador_a", password=CLAVE)
        respuesta = self.client.post(
            reverse("ingreso"), datos_basicos(accion="guardar", monto_8="99999999999999999999")
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "supera el máximo permitido")
        self.assertFalse(Qualification.objects.filter(origin="LOCAL").exists())
        self.assertEqual(AuditEvent.objects.count(), 0)


class D05DecimalesDelMonto(Escenario):
    """D-05: la pantalla admite 2 decimales y la base guarda el monto exacto del cálculo."""

    def setUp(self):
        self.client.login(username="operador_a", password=CLAVE)

    def test_monto_con_3_decimales_bloquea_calcular_y_grabar(self):
        for accion in ("calcular", "guardar"):
            respuesta = self.client.post(reverse("ingreso"), datos_basicos(accion=accion, monto_8="100,555"))
            self.assertContains(respuesta, "admite como máximo 2 decimales")
        self.assertFalse(Qualification.objects.filter(origin="LOCAL").exists())

    def test_la_pantalla_avisa_el_formato_y_lo_valida_en_el_navegador(self):
        respuesta = self.client.get(reverse("ingreso"))
        self.assertContains(respuesta, "máximo 2 decimales")
        self.assertContains(respuesta, 'pattern="\\s*[0-9.]*(,[0-9]{1,2})?\\s*"')

    def test_monto_con_2_decimales_se_graba_igual_que_se_calculo(self):
        self.client.post(reverse("ingreso"), datos_basicos(accion="guardar", monto_8="100,55"))
        local = Qualification.objects.get(origin="LOCAL")
        self.assertEqual(local.factors.get(position=8).amount, Decimal("100.55"))

    def test_la_base_guarda_el_monto_exacto_usado_en_el_calculo(self):
        from core.servicios import crear_local

        montos = {8: Decimal("100.555"), 9: Decimal("200"), 10: Decimal("300")}
        factores = calcular_factores(montos)
        datos = {
            "fiscal_year": 2026,
            "market": "ACN",
            "instrument": "SERVICIO",
            "payment_date": date(2026, 6, 30),
            "sequence": 10050,
            "dividend_number": 1,
        }
        local = crear_local(self.operador_a, datos, factores, montos)
        f8 = local.factors.get(position=8)
        self.assertEqual(f8.amount, Decimal("100.555"))
        guardados = sum(f.amount for f in local.factors.filter(position__in=range(8, 20)) if f.amount is not None)
        self.assertEqual(redondear(f8.amount / guardados), f8.value)
