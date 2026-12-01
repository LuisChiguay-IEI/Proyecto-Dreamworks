"""Lógica de negocio de suscripciones y pagos (la usan la API y las páginas web)."""
import uuid

from django.db import transaction
from guardian.shortcuts import assign_perm

from . import webpay
from .models import Pago, Suscripcion


class PagoNoPermitido(Exception):
    pass


def _nueva_orden_compra():
    # Máximo 26 caracteres según Transbank.
    return 'DW' + uuid.uuid4().hex[:20].upper()


def iniciar_pago(usuario, plan, url_retorno):
    """
    Crea la suscripción (pendiente) y el pago, y abre la transacción en Webpay.
    Devuelve el Pago con su token y la URL de Webpay.
    """
    if usuario.es_invitado:
        raise PagoNoPermitido('Las cuentas de invitado no pueden suscribirse. Crea una cuenta.')
    if not plan.activo:
        raise PagoNoPermitido('Este plan no está disponible.')

    with transaction.atomic():
        suscripcion = Suscripcion.objects.create(usuario=usuario, plan=plan)
        pago = Pago.objects.create(
            usuario=usuario,
            suscripcion=suscripcion,
            monto=plan.precio,
            orden_compra=_nueva_orden_compra(),
        )
        # Django Guardian: solo el dueño puede ver/cancelar su suscripción y ver su pago.
        assign_perm('suscripciones.view_suscripcion', usuario, suscripcion)
        assign_perm('suscripciones.change_suscripcion', usuario, suscripcion)
        assign_perm('suscripciones.view_pago', usuario, pago)

    try:
        datos = webpay.crear_transaccion(pago.orden_compra, str(usuario.pk), pago.monto, url_retorno)
    except webpay.ErrorWebpay as exc:
        pago.estado = 'error'
        pago.respuesta_webpay = {'error': str(exc)}
        pago.save(update_fields=['estado', 'respuesta_webpay', 'actualizado'])
        Suscripcion.objects.filter(pk=suscripcion.pk).update(estado='rechazada')
        raise

    pago.token = datos['token']
    pago.url_webpay = datos['url']
    pago.save(update_fields=['token', 'url_webpay', 'actualizado'])
    return pago


def procesar_retorno(datos):
    """
    Procesa la vuelta desde Webpay. `datos` son los parámetros GET o POST recibidos.

    Casos según Transbank:
      - solo token_ws                       -> pago terminado: hay que confirmarlo (commit)
      - TBK_TOKEN + TBK_ORDEN_COMPRA        -> el usuario anuló el pago
      - solo TBK_ORDEN_COMPRA (sin tokens)  -> se agotó el tiempo en el formulario
    Devuelve el Pago (o None si no se encuentra).
    """
    token = datos.get('token_ws')
    tbk_token = datos.get('TBK_TOKEN')
    orden = datos.get('TBK_ORDEN_COMPRA')

    if token and not tbk_token:
        return _confirmar(token)

    pago = None
    if tbk_token or token:
        pago = Pago.objects.filter(token=tbk_token or token).first()
    if pago is None and orden:
        pago = Pago.objects.filter(orden_compra=orden).first()
    if pago and pago.estado == 'iniciado':
        pago.estado = 'anulado'
        pago.save(update_fields=['estado', 'actualizado'])
        Suscripcion.objects.filter(pk=pago.suscripcion_id, estado='pendiente').update(estado='rechazada')
    return pago


def _confirmar(token):
    with transaction.atomic():
        pago = Pago.objects.select_for_update().select_related('suscripcion__plan').filter(token=token).first()
        if pago is None or pago.estado != 'iniciado':
            # No existe o ya fue procesado (por ejemplo, si el usuario recarga la página).
            return pago
        try:
            respuesta = webpay.confirmar_transaccion(token)
        except webpay.ErrorWebpay as exc:
            pago.estado = 'error'
            pago.respuesta_webpay = {'error': str(exc)}
            pago.save(update_fields=['estado', 'respuesta_webpay', 'actualizado'])
            Suscripcion.objects.filter(pk=pago.suscripcion_id).update(estado='rechazada')
            return pago

        pago.respuesta_webpay = respuesta
        if respuesta.get('response_code') == 0 and respuesta.get('status') == 'AUTHORIZED':
            pago.estado = 'aprobado'
            pago.codigo_autorizacion = str(respuesta.get('authorization_code') or '')
            numero = (respuesta.get('card_detail') or {}).get('card_number') or ''
            pago.tarjeta = str(numero)[-4:]
            pago.tipo_pago = str(respuesta.get('payment_type_code') or '')
            pago.save()
            pago.suscripcion.activar()
        else:
            pago.estado = 'rechazado'
            pago.save(update_fields=['estado', 'respuesta_webpay', 'actualizado'])
            Suscripcion.objects.filter(pk=pago.suscripcion_id).update(estado='rechazada')
        return pago


def cancelar(suscripcion):
    """Cancela la renovación. El acceso sigue hasta fecha_fin."""
    if suscripcion.estado != 'activa':
        raise PagoNoPermitido('Solo se puede cancelar una suscripción activa.')
    suscripcion.estado = 'cancelada'
    suscripcion.renovacion_automatica = False
    suscripcion.save(update_fields=['estado', 'renovacion_automatica'])
    return suscripcion
