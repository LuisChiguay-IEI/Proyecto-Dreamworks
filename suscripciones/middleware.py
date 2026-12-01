"""
Acceso tipo Netflix: el sitio (catálogo, centro de ayuda, favoritos, etc.)
solo está disponible para cuentas con una suscripción vigente.

- Visitante sin sesión            -> portada (/) con login y planes
- Cuenta sin suscripción vigente  -> /planes/ para pagar
- Administradores y técnicos      -> acceso completo (son el equipo de DreamWorks)
"""
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect

from .models import Suscripcion

# Rutas que se pueden visitar sin suscripción.
RUTAS_LIBRES = (
    '/static/', '/media/', '/api/', '/admin/',
    '/planes/', '/pagos/', '/suscripcion/',
    '/Login/', '/Register/', '/Logout/', '/Invitado/', '/favicon.ico',
)


class AccesoSuscriptoresMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        ruta = request.path
        if ruta == '/' or ruta.startswith(RUTAS_LIBRES):
            return self.get_response(request)

        usuario = request.user
        if not usuario.is_authenticated:
            return redirect('portada')

        if usuario.es_invitado:
            # El modo invitado ya no existe: se cierra cualquier sesión antigua.
            logout(request)
            return redirect('portada')

        if usuario.admin or usuario.tecnico:
            return self.get_response(request)

        if Suscripcion.vigente_de(usuario) is None:
            messages.info(request, 'Tu cuenta no tiene una suscripción activa. Elige un plan para entrar a DreamWorks.')
            return redirect('suscripciones:planes')

        return self.get_response(request)
