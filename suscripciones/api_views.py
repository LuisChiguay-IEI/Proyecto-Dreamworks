from django.urls import reverse
from guardian.shortcuts import get_objects_for_user
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from moduloPeliculas.permissions import EsAdminOSoloLectura

from . import services, webpay
from .models import Pago, Plan, Suscripcion
from .serializers import CrearSuscripcionSerializer, PagoSerializer, PlanSerializer, SuscripcionSerializer


class PlanViewSet(viewsets.ModelViewSet):
    """Planes de suscripción. Lectura pública; solo el admin los modifica."""
    serializer_class = PlanSerializer
    permission_classes = [EsAdminOSoloLectura]

    def get_queryset(self):
        if self.request.user.is_authenticated and self.request.user.admin:
            return Plan.objects.all()
        return Plan.objects.filter(activo=True)


class SuscripcionViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    """
    Suscripciones del usuario autenticado (JWT).

    - GET  /api/suscripciones/              -> mis suscripciones (Guardian filtra por permiso view)
    - POST /api/suscripciones/ {"plan": 1}  -> crea la suscripción e inicia el pago en Webpay
    - GET  /api/suscripciones/actual/       -> suscripción vigente
    - POST /api/suscripciones/{id}/cancelar/ -> cancela la renovación (permiso change de Guardian)
    """
    serializer_class = SuscripcionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return get_objects_for_user(
            self.request.user,
            'suscripciones.view_suscripcion',
            klass=Suscripcion.objects.select_related('plan', 'usuario'),
        )

    def create(self, request, *args, **kwargs):
        entrada = CrearSuscripcionSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        url_retorno = request.build_absolute_uri(reverse('suscripciones:webpay_retorno'))
        try:
            pago = services.iniciar_pago(request.user, entrada.validated_data['plan'], url_retorno)
        except services.PagoNoPermitido as exc:
            raise PermissionDenied(str(exc))
        except webpay.ErrorWebpay as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        checkout = request.build_absolute_uri(reverse('suscripciones:webpay_ir', args=[pago.token]))
        return Response({
            'suscripcion': SuscripcionSerializer(pago.suscripcion).data,
            'pago': PagoSerializer(pago).data,
            'webpay': {
                'token': pago.token,
                'url': pago.url_webpay,
                'checkout_url': checkout,
                'instrucciones': 'Abre checkout_url en el navegador para pagar con Webpay.',
            },
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def actual(self, request):
        suscripcion = Suscripcion.vigente_de(request.user)
        if suscripcion is None:
            return Response({'detail': 'No tienes una suscripción vigente.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(SuscripcionSerializer(suscripcion).data)

    @action(detail=True, methods=['post'])
    def cancelar(self, request, pk=None):
        suscripcion = self.get_object()
        if not request.user.has_perm('suscripciones.change_suscripcion', suscripcion):
            raise PermissionDenied('No puedes cancelar esta suscripción.')
        try:
            services.cancelar(suscripcion)
        except services.PagoNoPermitido as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(SuscripcionSerializer(suscripcion).data)


class PagoViewSet(viewsets.ReadOnlyModelViewSet):
    """Historial de pagos. Cada usuario ve solo los suyos (permiso view de Guardian)."""
    serializer_class = PagoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return get_objects_for_user(
            self.request.user,
            'suscripciones.view_pago',
            klass=Pago.objects.select_related('suscripcion__plan'),
        )
