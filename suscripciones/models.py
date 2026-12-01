from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class Plan(models.Model):
    """Plan de suscripción mensual al streaming de DreamWorks."""

    CALIDAD_CHOICES = [('HD', 'HD'), ('FullHD', 'Full HD'), ('4K', '4K + HDR')]

    nombre = models.CharField(max_length=40, unique=True)
    descripcion = models.CharField(max_length=200, blank=True)
    precio = models.PositiveIntegerField(help_text='Precio en pesos chilenos (CLP)')
    duracion_dias = models.PositiveSmallIntegerField(default=30)
    calidad = models.CharField(max_length=10, choices=CALIDAD_CHOICES, default='HD')
    pantallas = models.PositiveSmallIntegerField(default=1, help_text='Pantallas simultáneas')
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['precio']
        verbose_name_plural = 'planes'

    def __str__(self):
        return f'{self.nombre} (${self.precio:,})'.replace(',', '.')

    @property
    def meses(self):
        """Meses que cubre el plan (30 días = 1, 90 = 3, 365 = 12)."""
        return max(1, round(self.duracion_dias / 30.4))

    @property
    def precio_mensual(self):
        return round(self.precio / self.meses)

    @property
    def ahorro(self):
        """Porcentaje que se ahorra frente a pagar el plan mensual cada mes."""
        base = Plan.objects.filter(activo=True, duracion_dias__lte=31).order_by('precio').first()
        if base is None or self.meses == 1:
            return 0
        normal = base.precio * self.meses
        return max(0, round((normal - self.precio) * 100 / normal))


class Suscripcion(models.Model):
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente de pago'),
        ('activa', 'Activa'),
        ('rechazada', 'Pago rechazado'),
        ('cancelada', 'Cancelada'),
    ]

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='suscripciones')
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name='suscripciones')
    estado = models.CharField(max_length=12, choices=ESTADO_CHOICES, default='pendiente')
    renovacion_automatica = models.BooleanField(default=True)
    fecha_inicio = models.DateTimeField(null=True, blank=True)
    fecha_fin = models.DateTimeField(null=True, blank=True)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creada']
        verbose_name_plural = 'suscripciones'

    def __str__(self):
        return f'{self.usuario} · {self.plan.nombre} · {self.estado}'

    @property
    def vigente(self):
        """Activa o cancelada pero aún dentro del periodo pagado."""
        return (
            self.estado in ('activa', 'cancelada')
            and self.fecha_fin is not None
            and self.fecha_fin > timezone.now()
        )

    @classmethod
    def vigente_de(cls, usuario):
        """Suscripción con acceso vigente del usuario, o None."""
        if not usuario.is_authenticated:
            return None
        return (
            cls.objects.select_related('plan')
            .filter(usuario=usuario, estado__in=('activa', 'cancelada'), fecha_fin__gt=timezone.now())
            .order_by('-fecha_fin')
            .first()
        )

    def activar(self):
        """Activa el periodo pagado. Si ya tenía días vigentes, se suman al final."""
        ahora = timezone.now()
        anterior = Suscripcion.vigente_de(self.usuario)
        inicio = anterior.fecha_fin if anterior and anterior.pk != self.pk else ahora
        self.estado = 'activa'
        self.fecha_inicio = inicio
        self.fecha_fin = inicio + timedelta(days=self.plan.duracion_dias)
        self.save(update_fields=['estado', 'fecha_inicio', 'fecha_fin'])


class Pago(models.Model):
    """Cada intento de pago con Webpay Plus."""

    ESTADO_CHOICES = [
        ('iniciado', 'Iniciado'),
        ('aprobado', 'Aprobado'),
        ('rechazado', 'Rechazado'),
        ('anulado', 'Anulado por el usuario'),
        ('error', 'Error'),
    ]

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='pagos')
    suscripcion = models.ForeignKey(Suscripcion, on_delete=models.CASCADE, related_name='pagos')
    monto = models.PositiveIntegerField()
    orden_compra = models.CharField(max_length=26, unique=True)
    token = models.CharField(max_length=100, unique=True, null=True, blank=True)
    url_webpay = models.URLField(blank=True)
    estado = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='iniciado')
    codigo_autorizacion = models.CharField(max_length=20, blank=True)
    tarjeta = models.CharField(max_length=4, blank=True, help_text='Últimos 4 dígitos')
    tipo_pago = models.CharField(max_length=4, blank=True)
    respuesta_webpay = models.JSONField(null=True, blank=True)
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-creado']

    def __str__(self):
        return f'{self.orden_compra} · ${self.monto} · {self.estado}'
