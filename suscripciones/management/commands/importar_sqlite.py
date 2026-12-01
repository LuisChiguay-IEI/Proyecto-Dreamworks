"""
Copia los datos originales del proyecto (db.sqlite3) a PostgreSQL.

Se ejecuta en cada deploy desde build.sh, pero solo importa la PRIMERA vez:
si PostgreSQL ya tiene usuarios, no hace nada. Así los datos nuevos
(cuentas, suscripciones, pagos, consultas) nunca se pisan.
"""
import os
import tempfile

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connections, transaction

from moduloPeliculas.models import Pelicula
from online.models import Usuario
from suscripciones.models import Plan

EXCLUIR = ['contenttypes', 'auth.permission', 'sessions', 'admin.logentry', 'guardian']


class Command(BaseCommand):
    help = 'Importa una sola vez los datos de db.sqlite3 a la base PostgreSQL.'

    def handle(self, *args, **options):
        if 'legacy' not in settings.DATABASES or connections['default'].vendor == 'sqlite':
            self.stdout.write('No hay PostgreSQL configurado o no existe db.sqlite3: nada que importar.')
            return
        if Usuario.objects.using('default').exists():
            self.stdout.write('PostgreSQL ya tiene datos: no se importa nada.')
            return

        self.stdout.write('Importando los datos de db.sqlite3 a PostgreSQL...')
        # Deja la copia SQLite con las mismas tablas que el código actual.
        call_command('migrate', database='legacy', interactive=False, verbosity=0)

        descriptor, ruta = tempfile.mkstemp(suffix='.json')
        os.close(descriptor)
        try:
            call_command('dumpdata', database='legacy', exclude=EXCLUIR,
                         natural_foreign=True, output=ruta, verbosity=0)
            with transaction.atomic(using='default'):
                # Las migraciones ya crearon películas y planes de ejemplo:
                # se reemplazan por los del proyecto original.
                Pelicula.objects.using('default').all().delete()
                Plan.objects.using('default').all().delete()
                call_command('loaddata', ruta, database='default', verbosity=1)
        finally:
            os.remove(ruta)

        self.stdout.write(self.style.SUCCESS(
            f'Listo: {Usuario.objects.using("default").count()} usuarios y '
            f'{Pelicula.objects.using("default").count()} películas importadas.'))
