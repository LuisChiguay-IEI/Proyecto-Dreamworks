from django.contrib import admin
from guardian.admin import GuardedModelAdmin

from .models import Pago, Plan, Suscripcion


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'precio', 'calidad', 'pantallas', 'activo')
    list_editable = ('activo',)


@admin.register(Suscripcion)
class SuscripcionAdmin(GuardedModelAdmin):
    list_display = ('usuario', 'plan', 'estado', 'fecha_inicio', 'fecha_fin')
    list_filter = ('estado', 'plan')
    search_fields = ('usuario__usuario', 'usuario__correo')


@admin.register(Pago)
class PagoAdmin(GuardedModelAdmin):
    list_display = ('orden_compra', 'usuario', 'monto', 'estado', 'tarjeta', 'creado')
    list_filter = ('estado',)
    search_fields = ('orden_compra', 'usuario__usuario')
    readonly_fields = ('respuesta_webpay',)
