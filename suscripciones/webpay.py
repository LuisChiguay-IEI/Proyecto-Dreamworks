"""
Cliente mínimo de la API REST de Webpay Plus (Transbank), versión 1.2.

Flujo:
  1. crear_transaccion()   -> Transbank devuelve un token y una URL.
  2. El navegador del usuario se envía a esa URL (POST con token_ws) y paga.
  3. Transbank devuelve al usuario a nuestra return_url con token_ws.
  4. confirmar_transaccion(token) -> resultado final (aprobado o rechazado).

Documentación: https://www.transbankdevelopers.cl/referencia/webpay
"""
import requests
from django.conf import settings

RUTA_API = '/rswebpaytransaction/api/webpay/v1.2/transactions'
TIMEOUT = 20


class ErrorWebpay(Exception):
    pass


def _headers():
    return {
        'Tbk-Api-Key-Id': settings.WEBPAY_COMMERCE_CODE,
        'Tbk-Api-Key-Secret': settings.WEBPAY_API_KEY,
        'Content-Type': 'application/json',
    }


def _llamar(metodo, ruta, json=None):
    url = settings.WEBPAY_BASE_URL.rstrip('/') + RUTA_API + ruta
    try:
        respuesta = requests.request(metodo, url, json=json, headers=_headers(), timeout=TIMEOUT)
    except requests.RequestException as exc:
        raise ErrorWebpay(f'No fue posible conectar con Webpay: {exc}') from exc
    try:
        datos = respuesta.json()
    except ValueError:
        datos = {}
    if respuesta.status_code >= 400:
        raise ErrorWebpay(datos.get('error_message') or f'Webpay respondió {respuesta.status_code}')
    return datos


def crear_transaccion(orden_compra, sesion, monto, url_retorno):
    """Devuelve {'token': ..., 'url': ...}."""
    return _llamar('POST', '', {
        'buy_order': orden_compra,
        'session_id': sesion,
        'amount': int(monto),
        'return_url': url_retorno,
    })


def confirmar_transaccion(token):
    """Confirma (commit) la transacción. response_code == 0 significa aprobada."""
    return _llamar('PUT', f'/{token}')


def estado_transaccion(token):
    return _llamar('GET', f'/{token}')
