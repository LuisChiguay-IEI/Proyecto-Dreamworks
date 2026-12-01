from rest_framework import serializers
from .models import Pelicula, Resena


class ResenaSerializer(serializers.ModelSerializer):
    # El autor siempre es el usuario autenticado; no se puede enviar en el JSON.
    usuario = serializers.PrimaryKeyRelatedField(read_only=True)
    usuario_nombre = serializers.CharField(source='usuario.usuario', read_only=True)

    class Meta:
        model = Resena
        fields = ['id', 'pelicula', 'usuario', 'usuario_nombre', 'puntuacion', 'comentario', 'fecha', 'visible']
        read_only_fields = ['fecha', 'visible']


class PeliculaSerializer(serializers.ModelSerializer):
    cartel_url = serializers.ReadOnlyField()
    resenas = serializers.SerializerMethodField()

    class Meta:
        model = Pelicula
        fields = [
            'id', 'nombre', 'estado', 'sucursal', 'genero',
            'clasificacion', 'duracion', 'resena', 'sala',
            'fecha_exhibicion', 'hora_exhibicion', 'valor_ticket',
            'cartel_url', 'resenas'
        ]

    def get_resenas(self, obj):
        # Solo se muestran las reseñas visibles (las ocultas las modera el admin).
        visibles = [r for r in obj.resenas.all() if r.visible]
        return ResenaSerializer(visibles, many=True, context=self.context).data
