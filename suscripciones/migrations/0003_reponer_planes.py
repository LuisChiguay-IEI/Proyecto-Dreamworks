"""
Vuelve a crear los planes si faltan.

La importación desde db.sqlite3 los había borrado, porque la migración 0002
escribía en la base por defecto en vez de la que se estaba migrando.
"""
from django.db import migrations

PLANES = [
    {'nombre': 'Básico', 'descripcion': 'Todo el catálogo DreamWorks en HD en una pantalla.',
     'precio': 4990, 'calidad': 'HD', 'pantallas': 1},
    {'nombre': 'Estándar', 'descripcion': 'Full HD y dos pantallas a la vez para compartir en casa.',
     'precio': 7490, 'calidad': 'FullHD', 'pantallas': 2},
    {'nombre': 'Premium', 'descripcion': '4K + HDR y hasta cuatro pantallas simultáneas.',
     'precio': 9990, 'calidad': '4K', 'pantallas': 4},
]


def reponer(apps, schema_editor):
    Plan = apps.get_model('suscripciones', 'Plan')
    db = schema_editor.connection.alias
    for datos in PLANES:
        Plan.objects.using(db).get_or_create(nombre=datos['nombre'], defaults=datos)


class Migration(migrations.Migration):

    dependencies = [('suscripciones', '0002_planes_iniciales')]

    operations = [migrations.RunPython(reponer, migrations.RunPython.noop)]
