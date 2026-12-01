from rest_framework import serializers

from .models import Pago, Plan, Suscripcion


class PlanSerializer(serializers.ModelSerializer):
    meses = serializers.IntegerField(read_only=True)
    precio_mensual = serializers.IntegerField(read_only=True)
    ahorro = serializers.IntegerField(read_only=True, help_text='Porcentaje de ahorro frente al plan mensual')

    class Meta:
        model = Plan
        fields = ['id', 'nombre', 'descripcion', 'precio', 'duracion_dias', 'meses', 'precio_mensual', 'ahorro', 'activo']


class SuscripcionSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(read_only=True)
    usuario = serializers.CharField(source='usuario.usuario', read_only=True)
    vigente = serializers.BooleanField(read_only=True)

    class Meta:
        model = Suscripcion
        fields = ['id', 'usuario', 'plan', 'estado', 'vigente', 'renovacion_automatica',
                  'fecha_inicio', 'fecha_fin', 'creada']


class CrearSuscripcionSerializer(serializers.Serializer):
    plan = serializers.PrimaryKeyRelatedField(queryset=Plan.objects.filter(activo=True))


class PagoSerializer(serializers.ModelSerializer):
    plan = serializers.CharField(source='suscripcion.plan.nombre', read_only=True)

    class Meta:
        model = Pago
        fields = ['id', 'suscripcion', 'plan', 'monto', 'orden_compra', 'estado',
                  'codigo_autorizacion', 'tarjeta', 'tipo_pago', 'creado', 'actualizado']
