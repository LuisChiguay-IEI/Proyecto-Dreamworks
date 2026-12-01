from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from .models import Pelicula, Resena
from .permissions import EsAdminOSoloLectura, PermisoObjetoGuardian
from .serializers import PeliculaSerializer, ResenaSerializer


class PeliculaViewSet(viewsets.ModelViewSet):
    """
    Catálogo de películas.
    - GET: público.
    - POST / PUT / PATCH / DELETE: solo administradores.
    - GET /api/peliculas/{id}/ver/: requiere JWT y una suscripción vigente.
    """
    queryset = Pelicula.objects.prefetch_related('resenas__usuario').order_by('pk')
    serializer_class = PeliculaSerializer
    permission_classes = [EsAdminOSoloLectura]

    @action(detail=True, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def ver(self, request, pk=None):
        from suscripciones.models import Suscripcion

        pelicula = self.get_object()
        suscripcion = Suscripcion.vigente_de(request.user)
        if not request.user.admin and suscripcion is None:
            return Response(
                {
                    'detail': 'Necesitas una suscripción vigente para ver esta película.',
                    'planes': '/api/planes/',
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response({
            'pelicula': pelicula.nombre,
            'reproduccion_autorizada': True,
            'plan': suscripcion.plan.nombre if suscripcion else 'Administrador',
            'acceso_hasta': suscripcion.fecha_fin if suscripcion else None,
            'stream_url': f'/peliculas/{pelicula.pk}/',
        })


class ResenaViewSet(viewsets.ModelViewSet):
    """
    Reseñas de películas.
    - GET: público (solo reseñas visibles).
    - POST: usuarios autenticados (el autor es el usuario del token).
    - PUT / PATCH / DELETE: solo el autor (permiso por objeto con Django Guardian) o un admin.
    """
    serializer_class = ResenaSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, PermisoObjetoGuardian]

    def get_queryset(self):
        qs = Resena.objects.select_related('usuario', 'pelicula')
        if self.request.user.is_authenticated and self.request.user.admin:
            return qs
        return qs.filter(visible=True)

    def perform_create(self, serializer):
        if self.request.user.es_invitado:
            raise PermissionDenied('Las cuentas de invitado no pueden publicar reseñas.')
        # El signal post_save asigna los permisos de Guardian al autor.
        serializer.save(usuario=self.request.user)
