from datetime import date

from django.contrib.auth.models import Group
from django.http import HttpRequest
from django.test import Client, TestCase

from core.calculo import calcular_factores
from core.models import COLUMNAS, Broker, Factor, Qualification, User

CLAVE = "clave-de-prueba-segura-2026"
MONTOS_HDU = {8: 192770580, 9: 64161878, 10: 0, 11: 111812860, 25: 71298705, 30: 15837333}


class Cliente(Client):
    """Cliente de pruebas que entrega la solicitud al autenticar.

    django-axes necesita la solicitud (IP) para contar los intentos fallidos;
    el ``Client.login`` de Django no la pasa por defecto.
    """

    def login(self, **credenciales):
        solicitud = HttpRequest()
        solicitud.META["REMOTE_ADDR"] = "127.0.0.1"
        return super().login(request=solicitud, **credenciales)


class Escenario(TestCase):
    """Dos corredores, un usuario por perfil y una calificación oficial."""

    client_class = Cliente

    @classmethod
    def setUpTestData(cls):
        cls.a = Broker.objects.create(code="CA", name="Corredor A")
        cls.b = Broker.objects.create(code="CB", name="Corredor B")
        cls.operador_a = cls.usuario("operador_a", cls.a, "Operador")
        cls.consultor_a = cls.usuario("consultor_a", cls.a, "Consultor")
        cls.auditor_a = cls.usuario("auditor_a", cls.a, "Auditor")
        cls.operador_b = cls.usuario("operador_b", cls.b, "Operador")
        cls.tecnico = cls.usuario("admin_tecnico", None, "Administrador técnico", staff=True, superuser=True)
        cls.oficial = cls.calificacion(None, Qualification.Origin.OFICIAL, sequence=1)

    @staticmethod
    def usuario(username, broker, grupo, staff=False, superuser=False):
        user = User.objects.create_user(username, password=CLAVE, broker=broker, is_staff=staff, is_superuser=superuser)
        user.groups.add(Group.objects.get(name=grupo))
        return user

    @staticmethod
    def calificacion(broker, origin, sequence=10001, instrument="INSTR-A"):
        c = Qualification.objects.create(
            broker=broker,
            origin=origin,
            source=Qualification.Source.SISTEMA if broker is None else Qualification.Source.MANUAL,
            fiscal_year=2026,
            market=Qualification.Market.ACCIONES,
            instrument=instrument,
            payment_date=date(2026, 5, 15),
            sequence=sequence,
            dividend_number=1,
        )
        factores = calcular_factores(MONTOS_HDU)
        Factor.objects.bulk_create([Factor(qualification=c, position=col, value=factores[col]) for col in COLUMNAS])
        return c
