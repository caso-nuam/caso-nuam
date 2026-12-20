import hashlib
import logging
import re
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Prefetch
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from . import carga_csv
from .access import (
    AUDITOR,
    OPERADOR,
    business_required,
    has_business_access,
    own_local_or_404,
    registrar_denegado,
    visible_qualifications,
)
from .calculo import FactorError, a_decimal, calcular_factores, formato, validar_decimales_ingreso, validar_factores
from .forms import CargaForm, DatosBasicosForm, FiltroForm
from .models import COLUMNAS, AuditEvent, CargaArchivo, Factor, Qualification
from .servicios import campos_cambiados, crear_local, eliminar_local, modificar_local

logger = logging.getLogger(__name__)

# Filas por página en la grilla de calificaciones (paginador).
FILAS_POR_PAGINA = 15


def _numero_de_pagina(valor):
    """Normaliza ``?page``: un entero menor que 1 pasa a ser la página 1.

    Lo demás lo resuelve ``Paginator.get_page``: lo no numérico entrega la
    primera página y lo mayor que el total la última; nunca responde 500.
    """
    try:
        return 1 if int(valor) < 1 else valor
    except (TypeError, ValueError):
        return valor


MENSAJE_DUPLICADO = "Ya existe una calificación local con la misma llave para su corredor."


def acceso_denegado(request, exception=None):
    """Página 403 con una salida según el perfil (D-10).

    - Administrador técnico (staff sin perfil de negocio): a la administración.
    - Operador, consultor o auditor: al tablero principal.
    - Sesión sin perfil válido (p. ej. corredor inactivo): cerrar sesión y
      volver al login, porque el tablero también le sería denegado.
    """
    usuario = request.user
    if not usuario.is_authenticated:
        destino = "login"
    elif has_business_access(usuario):
        destino = "inicio"
    elif usuario.is_staff:
        destino = "admin"
    else:
        destino = "salir"
    return render(request, "403.html", {"destino": destino}, status=403)


def inicio(request):
    # D-10: el administrador técnico no tiene inicio de negocio; se le envía a
    # la administración en vez de mostrarle «Acceso denegado» sin salida.
    usuario = request.user
    # Sin sesión, la raíz muestra primero la bienvenida pública; las demás
    # páginas protegidas siguen llevando al login (LOGIN_URL no cambia).
    if not usuario.is_authenticated:
        return redirect("landing")
    if usuario.is_staff and not has_business_access(usuario):
        return redirect("admin:index")
    return _inicio_negocio(request)


@business_required()
def _inicio_negocio(request):
    visibles = visible_qualifications(request.user)
    contexto = {
        "total": visibles.count(),
        "locales": visibles.filter(origin=Qualification.Origin.LOCAL).count(),
        "pendientes_auditoria": AuditEvent.objects.filter(
            broker=request.user.broker, delivered_at__isnull=True
        ).count(),
    }
    return render(request, "core/inicio.html", contexto)


@business_required()
def calificaciones(request):
    """Mantenedor (HU-01): filtros validados y consulta filtrada en el servidor."""
    filtro = FiltroForm(request.GET or None)
    qs = visible_qualifications(request.user)
    if filtro.is_bound:
        if filtro.is_valid():
            datos = filtro.cleaned_data
            if datos["mercado"]:
                qs = qs.filter(market=datos["mercado"])
            if datos["origen"]:
                qs = qs.filter(origin=datos["origen"])
            if datos["ejercicio"]:
                qs = qs.filter(fiscal_year=datos["ejercicio"])
            if datos["instrumento"]:
                qs = qs.filter(instrument__icontains=datos["instrumento"].strip())
        else:
            # Filtros alterados en la URL: no se amplía la consulta.
            qs = qs.none()
    qs = qs.select_related("broker").prefetch_related(
        Prefetch("factors", queryset=Factor.objects.only("qualification_id", "position", "value"))
    )
    pagina = Paginator(
        # "id" al final: orden total y estable aunque dos filas empaten en el resto.
        qs.order_by("-fiscal_year", "instrument", "payment_date", "sequence", "id"),
        FILAS_POR_PAGINA,
    ).get_page(_numero_de_pagina(request.GET.get("page")))
    for c in pagina:
        valores = {f.position: f.value for f in c.factors.all()}
        c.vector = [valores.get(col) for col in COLUMNAS]
        c.suma_8_19 = sum((valores.get(col, Decimal("0")) for col in range(8, 20)), Decimal("0")) if valores else None
        c.editable = c.is_local and c.broker_id == request.user.broker_id
    parametros = request.GET.copy()
    parametros.pop("page", None)
    return render(
        request,
        "core/calificaciones.html",
        {"filtro": filtro, "pagina": pagina, "columnas": list(COLUMNAS), "parametros": parametros.urlencode()},
    )


@business_required()
def detalle(request, pk):
    # Un ID ajeno o inexistente responde 404 y no revela su existencia (PT-06).
    calificacion = visible_qualifications(request.user).filter(pk=pk).first()
    if calificacion is None:
        registrar_denegado(request, "Calificación de otro corredor o inexistente", pk)
        raise Http404("Calificación no encontrada")
    factores = list(calificacion.factors.all())
    suma = sum((f.value for f in factores if 8 <= f.position <= 19), Decimal("0"))
    return render(
        request,
        "core/detalle.html",
        {
            "c": calificacion,
            "factores": factores,
            "suma": formato(suma) if factores else None,
            "editable": calificacion.is_local and calificacion.broker_id == request.user.broker_id,
        },
    )


def _leer_columnas(post, prefijo):
    return {c: post.get(f"{prefijo}_{c}", "").strip() for c in COLUMNAS}


def _validar_montos_ingreso(montos: dict) -> None:
    """D-05: bloquea el cálculo y el grabado si un monto trae más de 2 decimales."""
    for c in COLUMNAS:
        texto = montos.get(c, "")
        if str(texto).strip():
            campo = f"Monto col. {c}"
            validar_decimales_ingreso(a_decimal(texto, campo), campo)


def _firma(montos: dict) -> str:
    """Huella de los montos con que se calcularon los factores en pantalla.

    Si el usuario cambia un monto y graba sin recalcular, la huella no
    coincide y el servidor recalcula; si coincide, respeta los ajustes
    manuales del paso 3.
    """
    try:
        normal = "|".join(str(a_decimal(montos.get(c) or "0").normalize()) for c in COLUMNAS)
    except FactorError:
        return ""
    return hashlib.sha256(normal.encode()).hexdigest()[:16]


def _formulario_calificacion(
    request, datos, guardar, inicial_montos=None, inicial_factores=None, titulo="", existente=None
):
    """Ingreso en 3 pasos, compartido por el alta y la modificación.

    Paso 1: datos del evento. Paso 2: montos (o factores directos).
    Paso 3: revisión de los 30 factores, que el usuario puede ajustar antes
    de grabar. Las validaciones se repiten siempre en el servidor.
    """
    vacio = {c: "" for c in COLUMNAS}
    modo = request.POST.get("modo", "montos")
    if request.method == "POST":
        montos = _leer_columnas(request.POST, "monto")
        factores_txt = _leer_columnas(request.POST, "factor")
    else:
        montos = inicial_montos or vacio
        factores_txt = inicial_factores or vacio
        if existente is not None and not any(inicial_montos.values()):
            modo = "factores"
    error = None
    suma = None
    firma = (
        request.POST.get("firma", "")
        if request.method == "POST"
        else (_firma(montos) if any(factores_txt.values()) else "")
    )

    if request.method == "POST" and datos.is_valid():
        accion = request.POST.get("accion")
        try:
            if accion == "calcular":
                if modo == "montos":
                    _validar_montos_ingreso(montos)
                    calculados = calcular_factores({c: v or 0 for c, v in montos.items()})
                    factores_txt = {c: formato(v) for c, v in calculados.items()}
                    firma = _firma(montos)
                    messages.info(request, "Paso 3: revise los factores calculados; puede ajustarlos antes de grabar.")
                else:
                    valores = {c: (v or "0") for c, v in factores_txt.items()}
                    suma = formato(validar_factores(valores))
                    messages.info(request, "Factores válidos. Confirme para grabar.")
            elif accion == "guardar":
                if modo == "montos":
                    _validar_montos_ingreso(montos)
                    calculados = calcular_factores({c: v or 0 for c, v in montos.items()})
                    ajustados = any(factores_txt.values()) and firma and firma == _firma(montos)
                    valores = {c: (v or "0") for c, v in factores_txt.items()} if ajustados else calculados
                else:
                    valores = {c: (v or "0") for c, v in factores_txt.items()}
                validar_factores(valores)
                calificacion = guardar(datos.cleaned_data, valores, montos if modo == "montos" else None)
                messages.success(request, "Calificación grabada y registrada en el log de auditoría.")
                return redirect("detalle", pk=calificacion.pk)
        except FactorError as exc:
            error = str(exc)
        except IntegrityError:
            error = MENSAJE_DUPLICADO
    elif request.method == "POST":
        error = "Revise los campos marcados en el paso 1."

    if suma is None:
        try:
            if all(v for v in factores_txt.values()):
                total = sum((a_decimal(factores_txt[c]) for c in range(8, 20)), Decimal("0"))
                suma = formato(total)
        except FactorError:
            suma = None
    # NUAM-43: el campo nombrado en el error queda marcado (aria-invalid) y enlazado al mensaje.
    marcado = re.match(r"(Monto|Factor) col\. (\d+):", error or "")
    invalido = (marcado.group(1).lower(), int(marcado.group(2))) if marcado else None
    filas = [
        {
            "col": c,
            "monto": montos.get(c, ""),
            "factor": factores_txt.get(c, ""),
            "monto_invalido": invalido == ("monto", c),
            "factor_invalido": invalido == ("factor", c),
        }
        for c in COLUMNAS
    ]
    return render(
        request,
        "core/ingreso.html",
        {
            "datos": datos,
            "modo": modo,
            "filas": filas,
            "error": error,
            "suma": suma,
            "titulo": titulo,
            "existente": existente,
            "firma": firma,
        },
    )


@business_required(OPERADOR)
def ingreso(request):
    """Ingreso manual de una calificación local (HU-02)."""
    datos = DatosBasicosForm(request.POST or None)

    def guardar(limpios, factores, montos):
        return crear_local(request.user, limpios, factores, montos)

    return _formulario_calificacion(request, datos, guardar, titulo="Nueva calificación local")


@business_required(OPERADOR)
def modificar(request, pk):
    """Modificación de una calificación local propia (HU-03).

    El servidor verifica el dueño: otro corredor, una oficial o un ID
    inexistente responden 404. Los campos de la llave no se modifican.
    """
    calificacion = own_local_or_404(request, pk)
    inicial = {
        "market": calificacion.market,
        "fiscal_year": calificacion.fiscal_year,
        "instrument": calificacion.instrument,
        "payment_date": calificacion.payment_date,
        "sequence": calificacion.sequence,
        "dividend_number": calificacion.dividend_number,
        "description": calificacion.description,
        "historical_value": calificacion.historical_value,
        "isfut": calificacion.isfut,
        # D-09: sin notación científica («0E-8») en el campo numérico.
        "update_factor": format(calificacion.update_factor, "f"),
    }
    datos = DatosBasicosForm(request.POST or None, initial=inicial, bloquear_clave=True)
    factores = {f.position: f for f in calificacion.factors.all()}
    montos_ini = {
        c: (
            format(factores[c].amount.normalize(), "f").replace(".", ",")
            if c in factores and factores[c].amount is not None
            else ""
        )
        for c in COLUMNAS
    }
    factores_ini = {c: (formato(factores[c].value) if c in factores else "") for c in COLUMNAS}

    def guardar(limpios, valores, montos):
        return modificar_local(request.user, calificacion, limpios, valores, montos)

    return _formulario_calificacion(
        request,
        datos,
        guardar,
        montos_ini,
        factores_ini,
        titulo=f"Modificar {calificacion.instrument}",
        existente=calificacion,
    )


@business_required(OPERADOR)
def eliminar(request, pk):
    """Eliminación unitaria con confirmación y por POST (HU-03)."""
    calificacion = own_local_or_404(request, pk)
    if request.method == "POST":
        eliminar_local(request.user, calificacion)
        messages.success(
            request,
            f"Calificación {calificacion.instrument} (secuencia {calificacion.sequence}) eliminada. "
            "Queda en el log de auditoría.",
        )
        return redirect("calificaciones")
    return render(request, "core/eliminar.html", {"c": calificacion})


@business_required(OPERADOR)
def carga(request):
    """Subida del CSV, validación de estructura y de filas (HU-04, HU-05)."""
    formulario = CargaForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and formulario.is_valid():
        archivo = formulario.cleaned_data["archivo"]
        try:
            contenido = archivo.read(settings.NUAM_CSV_MAX_BYTES + 1)
            registro, _ = carga_csv.registrar_carga(request.user, archivo.name, contenido)
        except carga_csv.ArchivoInvalido as exc:
            messages.error(request, f"Archivo rechazado: {exc}")
        except Exception:
            logger.exception("Error inesperado al procesar una carga CSV")
            messages.error(request, "No se pudo procesar el archivo. Intente nuevamente o contacte al soporte.")
        else:
            return redirect("carga_detalle", pk=registro.pk)
    recientes = CargaArchivo.objects.filter(broker=request.user.broker).defer("contenido")[:10]
    return render(request, "core/carga.html", {"formulario": formulario, "recientes": recientes})


@business_required(OPERADOR)
def carga_detalle(request, pk):
    """Vista previa del lote y confirmación transaccional."""
    registro = CargaArchivo.objects.filter(pk=pk, broker=request.user.broker).first()
    if registro is None:
        registrar_denegado(request, "Carga de otro corredor o inexistente", pk)
        raise Http404("Carga no encontrada")
    if request.method == "POST":
        if registro.estado != CargaArchivo.Estado.PREVISTA:
            messages.error(request, "Esta carga ya no se puede confirmar.")
        else:
            try:
                registro = carga_csv.confirmar(registro, request.user)
            except (carga_csv.LoteRechazado, FactorError) as exc:
                messages.error(request, str(exc))
            except IntegrityError:
                messages.error(
                    request, "Otra operación grabó una calificación con la misma llave. Vuelva a subir el archivo."
                )
            except Exception:
                logger.exception("Error inesperado al confirmar la carga %s", registro.pk)
                messages.error(request, "No se pudo grabar la carga. No se guardó ninguna fila.")
            else:
                messages.success(
                    request,
                    f"Carga confirmada: {registro.creadas} calificaciones creadas y "
                    f"{registro.actualizadas} actualizadas con vía «Archivo».",
                )
        return redirect("carga_detalle", pk=registro.pk)
    validas = []
    if registro.estado == CargaArchivo.Estado.PREVISTA:
        validas = carga_csv.analizar(bytes(registro.contenido), request.user).validas
    return render(request, "core/carga_detalle.html", {"carga": registro, "validas": validas})


@business_required(OPERADOR)
def carga_errores(request, pk):
    """HU-09: descarga el reporte de errores de una carga del propio corredor."""
    registro = CargaArchivo.objects.filter(pk=pk, broker=request.user.broker).first()
    if registro is None:
        registrar_denegado(request, "Carga de otro corredor o inexistente", pk)
        raise Http404("Carga no encontrada")
    if not registro.errores:
        raise Http404("La carga no tiene errores")
    respuesta = HttpResponse(carga_csv.reporte_errores(registro), content_type="text/csv; charset=utf-8")
    respuesta["Content-Disposition"] = f'attachment; filename="carga-{registro.pk}-errores.csv"'
    return respuesta


@business_required(AUDITOR)
def historial(request):
    eventos = list(AuditEvent.objects.filter(broker=request.user.broker).select_related("actor")[:200])
    for e in eventos:
        e.cambiados = campos_cambiados(e.changes)
    return render(request, "core/historial.html", {"eventos": eventos})


@business_required(AUDITOR)
def evento(request, pk):
    e = get_object_or_404(AuditEvent.objects.select_related("actor"), pk=pk, broker=request.user.broker)
    antes, despues = e.changes.get("antes") or {}, e.changes.get("despues") or {}
    claves = [k for k in (despues or antes) if k not in ("factores", "montos")]
    filas = [{"campo": k, "antes": antes.get(k, "—"), "despues": despues.get(k, "—")} for k in claves]
    for grupo, letra in (("factores", "F"), ("montos", "M")):
        a, d = antes.get(grupo) or {}, despues.get(grupo) or {}
        for col in sorted(set(a) | set(d), key=int):
            if a.get(col) != d.get(col):
                filas.append({"campo": f"{letra}{col}", "antes": a.get(col, "—"), "despues": d.get(col, "—")})
    extra = {k: v for k, v in e.changes.items() if k not in ("antes", "despues")}
    return render(request, "core/evento.html", {"e": e, "filas": filas, "extra": extra})
