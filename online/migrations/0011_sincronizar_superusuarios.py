"""Los administradores importados desde db.sqlite3 quedaron sin is_superuser."""
from django.db import migrations


def sincronizar(apps, schema_editor):
    Usuario = apps.get_model('online', 'Usuario')
    db = schema_editor.connection.alias
    Usuario.objects.using(db).filter(admin=True).update(is_superuser=True)


class Migration(migrations.Migration):

    dependencies = [('online', '0010_usuario_permisos')]

    operations = [migrations.RunPython(sincronizar, migrations.RunPython.noop)]
