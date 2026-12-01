"""Páginas web de planes y el retorno desde Webpay."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from . import services, webpay
from .models import Pago, Plan, Suscripcion


def tiene_acceso(usuario):
    """True si la cuenta puede entrar al sitio: equipo de DreamWorks o suscripción vigente."""
    if not usuario.is_authenticated or usuario.es_invitado:
        return False
    return usuario.admin or usuario.tecnico or Suscripcion.vigente_de(usuario) is not None


# Afiches optimizados (WebP) que se muestran en la portada.
AFICHES = [
    ('Shrek', 'shrek'), ('Cómo entrenar a tu dragón', 'dragon'), ('Kung Fu Panda', 'panda'),
    ('El Gato con Botas', 'gato'), ('Madagascar', 'madagascar'), ('Los Croods', 'croods'),
    ('Pollitos en fuga', 'pollitos'),
]


def _fila(desde):
    """Una fila del muro de afiches, rotada y duplicada para que el desplazamiento no tenga cortes."""
    fila = AFICHES[desde:] + AFICHES[:desde]
    fila = fila * 2
    return fila + fila


def portada(request):
    """Portada tipo Netflix: iniciar sesión o suscribirse."""
    if tiene_acceso(request.user):
        return redirect('peliculas:catalogo')
    if request.user.is_authenticated:
        return redirect('suscripciones:planes')
    return render(request, 'suscripciones/portada.html', {
        'planes': Plan.objects.filter(activo=True),
        'afiches': AFICHES,
        'muro': [_fila(0), _fila(3), _fila(5), _fila(2)],
    })


def planes(request):
    if not request.user.is_authenticated:
        return redirect(reverse('portada') + '#planes')
    plan_elegido = request.GET.get('plan', '')
    contexto = {
        'planes': Plan.objects.filter(activo=True),
        'actual': Suscripcion.vigente_de(request.user),
        'pagos': Pago.objects.filter(usuario=request.user).select_related('suscripcion__plan')[:10],
        'tiene_acceso': tiene_acceso(request.user),
        'plan_elegido': int(plan_elegido) if plan_elegido.isdigit() else None,
    }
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
    """
    Página de pago dentro de DreamWorks: resumen, tarjeta de prueba y botón que abre
    Webpay en otra pestaña. El estado del pago se actualiza solo (ver pago_estado).
    """
    pago = get_object_or_404(Pago.objects.select_related('suscripcion__plan'), token=token)
    if pago.estado != 'iniciado':
        # Ya terminó: se muestra directamente el resultado.
        return redirect('suscripciones:webpay_resultado', token=token)
    return render(request, 'suscripciones/pago.html', {'pago': pago, 'tiene_acceso': tiene_acceso(request.user)})


def resultado_pago(request, token):
    """Resultado de un pago ya procesado (la página de pago se transforma en esta)."""
    pago = get_object_or_404(Pago.objects.select_related('suscripcion__plan'), token=token)
    return render(request, 'suscripciones/resultado.html', {'pago': pago, 'tiene_acceso': tiene_acceso(request.user)})


def pago_estado(request, token):
    """Estado actual del pago en JSON (la página de pago lo consulta cada pocos segundos)."""
    pago = get_object_or_404(Pago.objects.select_related('suscripcion'), token=token)
    fin = pago.suscripcion.fecha_fin
    return JsonResponse({
        'estado': pago.estado,
        'estado_texto': pago.get_estado_display(),
        'acceso_hasta': fin.strftime('%d-%m-%Y') if fin and pago.estado == 'aprobado' else None,
    })


@csrf_exempt  # Transbank vuelve desde su dominio, sin token CSRF.
@require_http_methods(['GET', 'POST'])
def webpay_retorno(request):
    datos = request.POST if request.method == 'POST' else request.GET
    pago = services.procesar_retorno(datos)
    return render(request, 'suscripciones/resultado.html', {
        'pago': pago, 'tiene_acceso': tiene_acceso(request.user), 'desde_webpay': True,
    })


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
