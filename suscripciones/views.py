"""Páginas web de planes y el retorno desde Webpay."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from . import services, webpay
from .models import Pago, Plan, Suscripcion


def planes(request):
    contexto = {'planes': Plan.objects.filter(activo=True), 'actual': None, 'pagos': []}
    if request.user.is_authenticated:
        contexto['actual'] = Suscripcion.vigente_de(request.user)
        contexto['pagos'] = Pago.objects.filter(usuario=request.user).select_related('suscripcion__plan')[:10]
    return render(request, 'suscripciones/planes.html', contexto)


@login_required
@require_POST
def pagar(request, plan_id):
    plan = get_object_or_404(Plan, pk=plan_id, activo=True)
    url_retorno = request.build_absolute_uri(reverse('suscripciones:webpay_retorno'))
    try:
        pago = services.iniciar_pago(request.user, plan, url_retorno)
    except services.PagoNoPermitido as exc:
        messages.error(request, str(exc))
        return redirect('suscripciones:planes')
    except webpay.ErrorWebpay as exc:
        messages.error(request, f'No pudimos iniciar el pago: {exc}')
        return redirect('suscripciones:planes')
    return redirect('suscripciones:webpay_ir', token=pago.token)


def ir_a_webpay(request, token):
    """Envía el navegador a Webpay con un formulario POST (token_ws), como pide Transbank."""
    pago = get_object_or_404(Pago, token=token)
    if pago.estado != 'iniciado' or not pago.url_webpay:
        raise Http404('Este pago ya fue procesado.')
    return render(request, 'suscripciones/redirigir.html', {'pago': pago})


@csrf_exempt  # Transbank vuelve desde su dominio, sin token CSRF.
@require_http_methods(['GET', 'POST'])
def webpay_retorno(request):
    datos = request.POST if request.method == 'POST' else request.GET
    pago = services.procesar_retorno(datos)
    return render(request, 'suscripciones/resultado.html', {'pago': pago})


@login_required
@require_POST
def cancelar(request, pk):
    suscripcion = get_object_or_404(Suscripcion, pk=pk)
    if not request.user.has_perm('suscripciones.change_suscripcion', suscripcion):
        messages.error(request, 'No puedes cancelar esta suscripción.')
    else:
        try:
            services.cancelar(suscripcion)
            messages.success(request, 'Cancelaste la renovación. Mantienes el acceso hasta el fin del periodo pagado.')
        except services.PagoNoPermitido as exc:
            messages.error(request, str(exc))
    return redirect('suscripciones:planes')
