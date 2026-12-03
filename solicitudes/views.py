from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from .forms import FiltroSolicitudForm, RespuestaForm
from .models import Bitacora
from .selectors import aplicar_filtros, solicitudes_autorizadas

TAMANO_PAGINA = 10

@login_required
def listado(request):
    form = FiltroSolicitudForm(request.GET)
    queryset = solicitudes_autorizadas(request.user)
    if form.is_valid():
        queryset = aplicar_filtros(queryset, form.cleaned_data)
    else:
        queryset = queryset.none()
    page_obj = Paginator(queryset, TAMANO_PAGINA).get_page(request.GET.get("page"))
    parametros = request.GET.copy()
    parametros.pop("page", None)
    return render(request, "solicitudes/listado.html", {
        "form": form, "page_obj": page_obj, "filtros": parametros.urlencode(),
    })

def obtener_propia(request, pk):
    return get_object_or_404(solicitudes_autorizadas(request.user), pk=pk)

def render_detalle(request, solicitud, respuesta_form=None):
    if respuesta_form is None and solicitud.puede_responder(request.user):
        respuesta_form = RespuestaForm()
    return render(request, "solicitudes/detalle.html", {
        "solicitud": solicitud,
        "respuesta_form": respuesta_form,
        "puede_cerrar": solicitud.puede_cerrar(request.user),
    })

@login_required
def detalle(request, pk):
    return render_detalle(request, obtener_propia(request, pk))

@login_required
def responder(request, pk):
    solicitud = obtener_propia(request, pk)
    if not solicitud.puede_responder(request.user):
        raise Http404
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    form = RespuestaForm(request.POST)
    if not form.is_valid():
        return render_detalle(request, solicitud, form)
    Bitacora.registrar_respuesta(solicitud, request.user, form.cleaned_data["texto"])
    messages.success(request, "Respuesta registrada.")
    return redirect("detalle", pk=pk)

@login_required
def cerrar(request, pk):
    solicitud = obtener_propia(request, pk)
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    if solicitud.cerrar(request.user):
        messages.success(request, "Solicitud cerrada.")
    return redirect("detalle", pk=pk)
