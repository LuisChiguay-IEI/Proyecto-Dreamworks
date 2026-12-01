"""Endpoints de cuenta para la API: registro y perfil del usuario autenticado."""
from django.contrib.auth.password_validation import validate_password
from rest_framework import generics, permissions, serializers
from rest_framework.response import Response

from .models import Usuario


class RegistroSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = Usuario
        fields = ['id', 'usuario', 'correo', 'password', 'nombre', 'apellido']

    def create(self, validated_data):
        password = validated_data.pop('password')
        return Usuario.objects.create_user(password=password, **validated_data)


class RegistroView(generics.CreateAPIView):
    """POST /api/registro/ — crea una cuenta de cliente (no requiere token)."""
    serializer_class = RegistroSerializer
    permission_classes = [permissions.AllowAny]
    authentication_classes = []


class PerfilView(generics.GenericAPIView):
    """GET /api/perfil/ — datos del usuario dueño del token y su suscripción vigente."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from suscripciones.models import Suscripcion
        from suscripciones.serializers import SuscripcionSerializer

        u = request.user
        vigente = Suscripcion.vigente_de(u)
        return Response({
            'id': u.pk,
            'usuario': u.usuario,
            'correo': u.correo,
            'nombre': u.nombre,
            'apellido': u.apellido,
            'perfil': u.perfil,
            'suscripcion_vigente': SuscripcionSerializer(vigente).data if vigente else None,
        })
