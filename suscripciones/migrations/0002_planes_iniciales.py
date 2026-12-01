from django.db import migrations

PLANES = [
    {'nombre': 'Básico', 'descripcion': 'Todo el catálogo DreamWorks en HD en una pantalla.',
     'precio': 4990, 'calidad': 'HD', 'pantallas': 1},
    {'nombre': 'Estándar', 'descripcion': 'Full HD y dos pantallas a la vez para compartir en casa.',
     'precio': 7490, 'calidad': 'FullHD', 'pantallas': 2},
    {'nombre': 'Premium', 'descripcion': '4K + HDR y hasta cuatro pantallas simultáneas.',
     'precio': 9990, 'calidad': '4K', 'pantallas': 4},
]


def crear_planes(apps, schema_editor):
    Plan = apps.get_model('suscripciones', 'Plan')
    db = schema_editor.connection.alias  # escribir en la base que se está migrando
    for datos in PLANES:
        Plan.objects.using(db).get_or_create(nombre=datos['nombre'], defaults=datos)


def borrar_planes(apps, schema_editor):
    Plan = apps.get_model('suscripciones', 'Plan')
    Plan.objects.using(schema_editor.connection.alias).filter(nombre__in=[p['nombre'] for p in PLANES]).delete()


class Migration(migrations.Migration):

    dependencies = [('suscripciones', '0001_initial')]

    operations = [migrations.RunPython(crear_planes, borrar_planes)]
