from django.core.management.base import BaseCommand
from guardian.shortcuts import assign_perm

from moduloPeliculas.models import Resena
from suscripciones.models import Pago, Suscripcion


class Command(BaseCommand):
    help = 'Asigna los permisos por objeto (Django Guardian) a los datos que ya existían.'

    def handle(self, *args, **options):
        total = 0
        for resena in Resena.objects.select_related('usuario'):
            assign_perm('moduloPeliculas.change_resena', resena.usuario, resena)
            assign_perm('moduloPeliculas.delete_resena', resena.usuario, resena)
            total += 1
        for suscripcion in Suscripcion.objects.select_related('usuario'):
            assign_perm('suscripciones.view_suscripcion', suscripcion.usuario, suscripcion)
            assign_perm('suscripciones.change_suscripcion', suscripcion.usuario, suscripcion)
            total += 1
        for pago in Pago.objects.select_related('usuario'):
            assign_perm('suscripciones.view_pago', pago.usuario, pago)
            total += 1
        self.stdout.write(self.style.SUCCESS(f'Permisos revisados en {total} objetos.'))
