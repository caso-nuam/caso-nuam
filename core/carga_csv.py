"""Carga masiva por CSV (HU-04 factores, HU-05 montos; clase 12).

Flujo: subir → validar estructura → validar filas → vista previa → grabar →
registrar. Decisión de diseño del informe (sección 4): una fila inválida
rechaza el lote completo y se informan fila, campo y motivo. Al confirmar
se crea o actualiza cada calificación según la llave única, dentro del
corredor de la sesión y en una sola transacción.

Formato: UTF-8 (con o sin BOM), separador punto y coma, fechas DD-MM-AAAA,
coma decimal (el punto solo como separador de miles). Encabezados obligatorios y en el orden de ENCABEZADO.
"""

import csv
import hashlib
import io
from dataclasses import dataclass, field

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .calculo import FactorError, a_decimal, calcular_factores, validar_decimales_ingreso, validar_factores
from .forms import DatosBasicosForm
from .models import COLUMNAS, CargaArchivo, Qualification
from .servicios import CAMPOS_CLAVE, crear_local, modificar_local

COLUMNAS_EVENTO = [
    "tipo_carga",
    "ejercicio",
    "mercado",
    "instrumento",
    "fecha_pago",
    "secuencia",
    "numero_dividendo",
    "valor_historico",
    "descripcion",
]
ENCABEZADO = [*COLUMNAS_EVENTO, *[f"c{c}" for c in COLUMNAS]]
TIPOS = ("MONTOS", "FACTORES")
# Campo del formulario → columna del CSV, para informar el error con el nombre que ve el usuario.
CAMPO_CSV = {
    "market": "mercado",
    "fiscal_year": "ejercicio",
    "instrument": "instrumento",
    "payment_date": "fecha_pago",
    "sequence": "secuencia",
    "dividend_number": "numero_dividendo",
    "historical_value": "valor_historico",
    "description": "descripcion",
}


class ArchivoInvalido(ValueError):
    """El archivo completo se rechaza antes de revisar filas."""


@dataclass
class FilaValida:
    fila: int
    tipo: str
    datos: dict
    factores: dict
    montos: dict | None
    operacion: str = "Crear"


@dataclass
class Resultado:
    validas: list[FilaValida] = field(default_factory=list)
    errores: list[dict] = field(default_factory=list)


def huella(contenido: bytes) -> str:
    return hashlib.sha256(contenido).hexdigest()


def leer_filas(contenido: bytes) -> list[tuple[int, list[str]]]:
    """Valida tamaño, codificación, separador y encabezados. Devuelve las filas."""
    if len(contenido) > settings.NUAM_CSV_MAX_BYTES:
        raise ArchivoInvalido(f"El archivo supera el tamaño máximo de {settings.NUAM_CSV_MAX_BYTES // 1024} KB.")
    if b"\x00" in contenido or contenido.startswith((b"PK\x03\x04", b"\xd0\xcf\x11\xe0")):
        raise ArchivoInvalido("El archivo no es un CSV de texto (parece un Excel u otro binario renombrado).")
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ArchivoInvalido("El archivo debe estar codificado en UTF-8.") from exc
    lector = csv.reader(io.StringIO(texto, newline=""), delimiter=";")
    encabezado = [c.strip().lower() for c in next(lector, [])]
    if len(encabezado) == 1 and ("," in encabezado[0] or "\t" in encabezado[0]):
        raise ArchivoInvalido("El separador de columnas debe ser punto y coma (;).")
    if encabezado != ENCABEZADO:
        faltan = [c for c in ENCABEZADO if c not in encabezado]
        detalle = f" Faltan: {', '.join(faltan[:5])}." if faltan else " Revise el orden de las columnas."
        raise ArchivoInvalido("Los encabezados no coinciden con el formato de carga." + detalle)
    filas = []
    # D-06: el número informado es la línea del archivo donde empieza el
    # registro (la 1 es el encabezado), aunque una celda entre comillas
    # traiga saltos de línea y el registro ocupe varias líneas.
    ultima_linea = lector.line_num
    for fila in lector:
        numero, ultima_linea = ultima_linea + 1, lector.line_num
        if not any(celda.strip() for celda in fila):
            continue
        filas.append((numero, fila))
        if len(filas) > settings.NUAM_CSV_MAX_FILAS:
            raise ArchivoInvalido(f"El archivo supera el máximo de {settings.NUAM_CSV_MAX_FILAS} filas.")
    if not filas:
        raise ArchivoInvalido("El archivo no tiene filas de datos.")
    return filas


def _error(numero, campo, motivo):
    return {"fila": numero, "campo": campo, "motivo": motivo}


def _celda_segura(valor) -> str:
    """Evita que una planilla interprete el texto como fórmula (inyección CSV)."""
    texto = str(valor)
    return "'" + texto if texto.startswith(("=", "+", "-", "@", "\t", "\r")) else texto


def reporte_errores(carga: CargaArchivo) -> bytes:
    """HU-09: errores de una carga en CSV, con el mismo formato que el importador.

    UTF-8 con BOM (Excel lo abre con tildes), separador punto y coma y una fila
    por error con la fila del archivo, el campo y el motivo.
    """
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    escritor.writerow(["Fila", "Campo", "Motivo"])
    for e in carga.errores:
        escritor.writerow([e.get("fila", ""), _celda_segura(e.get("campo", "")), _celda_segura(e.get("motivo", ""))])
    return ("\ufeff" + salida.getvalue()).encode("utf-8")


def validar_fila(numero: int, fila: list[str]) -> FilaValida:
    """Aplica a una fila las mismas reglas del ingreso manual.

    Lanza ValueError con (campo, motivo) si la fila no es válida.
    """
    if len(fila) != len(ENCABEZADO):
        raise ValueError("estructura", f"La fila tiene {len(fila)} columnas y se esperaban {len(ENCABEZADO)}.")
    celdas = dict(zip(ENCABEZADO, (c.strip() for c in fila), strict=True))
    tipo = celdas["tipo_carga"].upper()
    if tipo not in TIPOS:
        raise ValueError("tipo_carga", "Debe ser MONTOS o FACTORES.")
    try:
        historico = str(a_decimal(celdas["valor_historico"] or "0", "valor_historico"))
    except FactorError as exc:
        raise ValueError("valor_historico", str(exc)) from exc
    formulario = DatosBasicosForm(
        {
            "market": celdas["mercado"].upper(),
            "fiscal_year": celdas["ejercicio"],
            "instrument": celdas["instrumento"],
            "payment_date": celdas["fecha_pago"],
            "sequence": celdas["secuencia"],
            "dividend_number": celdas["numero_dividendo"] or "0",
            "historical_value": historico,
            "description": celdas["descripcion"],
            "update_factor": "0",
        }
    )
    if not formulario.is_valid():
        nombre, mensajes = next(iter(formulario.errors.items()))
        etiqueta = CAMPO_CSV.get(nombre, nombre)
        motivo = mensajes[0]
        if nombre == "payment_date":
            motivo = "Fecha inválida: use DD-MM-AAAA con una fecha que exista."
        elif nombre == "market":
            motivo = f"Mercado «{celdas['mercado']}» no permitido: use ACN, CFI o FM."
        raise ValueError(etiqueta, motivo)
    valores = {c: celdas[f"c{c}"] or "0" for c in COLUMNAS}
    try:
        if tipo == "MONTOS":
            montos = {c: validar_decimales_ingreso(a_decimal(v, f"c{c}"), f"c{c}") for c, v in valores.items()}
            factores = calcular_factores(montos)
        else:
            montos = None
            factores = {c: a_decimal(v, f"c{c}") for c, v in valores.items()}
            validar_factores(factores)
    except FactorError as exc:
        raise ValueError("montos" if tipo == "MONTOS" else "factores", str(exc)) from exc
    return FilaValida(numero, tipo, formulario.cleaned_data, factores, montos)


def clave(datos: dict) -> tuple:
    return tuple(datos[c] for c in CAMPOS_CLAVE)


def analizar(contenido: bytes, user) -> Resultado:
    """Valida el archivo completo y prepara la vista previa."""
    resultado = Resultado()
    vistas: dict[tuple, int] = {}
    for numero, fila in leer_filas(contenido):
        try:
            valida = validar_fila(numero, fila)
        except ValueError as exc:
            campo, motivo = exc.args if len(exc.args) == 2 else ("fila", str(exc))
            resultado.errores.append(_error(numero, campo, motivo))
            continue
        k = clave(valida.datos)
        if k in vistas:
            resultado.errores.append(
                _error(numero, "llave", f"Calificación repetida: misma llave que la fila {vistas[k]}.")
            )
            continue
        vistas[k] = numero
        resultado.validas.append(valida)
    existentes = _existentes(user, [v.datos for v in resultado.validas])
    for valida in resultado.validas:
        if clave(valida.datos) in existentes:
            valida.operacion = "Actualizar"
    return resultado


def _existentes(user, lista_datos) -> dict[tuple, Qualification]:
    if not lista_datos:
        return {}
    instrumentos = {d["instrument"] for d in lista_datos}
    qs = Qualification.objects.filter(
        broker=user.broker, origin=Qualification.Origin.LOCAL, active=True, instrument__in=instrumentos
    )
    return {tuple(getattr(q, c) for c in CAMPOS_CLAVE): q for q in qs}


def registrar_carga(user, nombre: str, contenido: bytes) -> tuple[CargaArchivo, Resultado]:
    """Guarda el CSV original con su huella y el resultado de la validación."""
    resultado = analizar(contenido, user)
    carga = CargaArchivo.objects.create(
        broker=user.broker,
        actor=user,
        nombre=nombre[:255],
        sha256=huella(contenido),
        tamano=len(contenido),
        contenido=contenido,
        estado=CargaArchivo.Estado.RECHAZADA if resultado.errores else CargaArchivo.Estado.PREVISTA,
        filas_ok=len(resultado.validas),
        filas_error=len(resultado.errores),
        errores=resultado.errores,
    )
    return carga, resultado


class LoteRechazado(ValueError):
    pass


def confirmar(carga: CargaArchivo, user) -> CargaArchivo:
    """Graba el lote: crea o actualiza por llave única, todo o nada.

    Vuelve a validar el CSV guardado (no confía en la vista previa) y usa el
    corredor de la sesión, nunca uno escrito en el archivo.
    """
    contenido = bytes(carga.contenido)
    if huella(contenido) != carga.sha256:
        raise LoteRechazado("El archivo guardado no coincide con su huella.")
    resultado = analizar(contenido, user)
    if resultado.errores:
        raise LoteRechazado("El lote tiene filas con error y no se grabó ninguna.")
    creadas = actualizadas = 0
    with transaction.atomic():
        carga = CargaArchivo.objects.select_for_update().get(pk=carga.pk, estado=CargaArchivo.Estado.PREVISTA)
        existentes = _existentes(user, [v.datos for v in resultado.validas])
        for valida in resultado.validas:
            log = {"carga": carga.pk, "archivo": carga.nombre, "sha256": carga.sha256, "fila": valida.fila}
            actual = existentes.get(clave(valida.datos))
            if actual is None:
                crear_local(user, valida.datos, valida.factores, valida.montos, Qualification.Source.ARCHIVO, log)
                creadas += 1
            else:
                # El CSV no trae ISFUT ni factor de actualización: se conservan.
                datos = {k: v for k, v in valida.datos.items() if k not in ("isfut", "update_factor")}
                modificar_local(user, actual, datos, valida.factores, valida.montos, Qualification.Source.ARCHIVO, log)
                actualizadas += 1
        carga.estado = CargaArchivo.Estado.CONFIRMADA
        carga.confirmed_at = timezone.now()
        carga.creadas, carga.actualizadas = creadas, actualizadas
        carga.save(update_fields=["estado", "confirmed_at", "creadas", "actualizadas"])
    return carga
