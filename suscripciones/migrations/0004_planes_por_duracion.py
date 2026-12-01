"""
Los planes se diferencian por duración (no por calidad ni pantallas):
Mensual, Trimestral y Anual, con descuento por pagar más meses.
Se actualizan los planes existentes para no romper suscripciones ya creadas.
"""
from django.db import migrations

CAMBIOS = [
    ('Básico', {'nombre': 'Mensual', 'precio': 4990, 'duracion_dias': 30,
                'descripcion': 'Acceso completo a DreamWorks por un mes.'}),
    ('Estándar', {'nombre': 'Trimestral', 'precio': 13490, 'duracion_dias': 90,
                  'descripcion': 'Tres meses de acceso completo pagando menos por mes.'}),
    ('Premium', {'nombre': 'Anual', 'precio': 47900, 'duracion_dias': 365,
                 'descripcion': 'Un año entero de DreamWorks al mejor precio.'}),
]


def a_duracion(apps, schema_editor):
    Plan = apps.get_model('suscripciones', 'Plan')
    db = schema_editor.connection.alias
    for antiguo, datos in CAMBIOS:
        plan = Plan.objects.using(db).filter(nombre=antiguo).first()
        if plan is None:
            plan = Plan.objects.using(db).filter(nombre=datos['nombre']).first() or Plan(activo=True)
        for campo, valor in datos.items():
            setattr(plan, campo, valor)
        plan.save(using=db)


class Migration(migrations.Migration):

    dependencies = [('suscripciones', '0003_reponer_planes')]

    operations = [migrations.RunPython(a_duracion, migrations.RunPython.noop)]
