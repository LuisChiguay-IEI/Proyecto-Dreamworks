from django.db import migrations, models


def sincronizar_superusuarios(apps, schema_editor):
    Usuario = apps.get_model('online', 'Usuario')
    Usuario.objects.using(schema_editor.connection.alias).filter(admin=True).update(is_superuser=True)


class Migration(migrations.Migration):
    """Agrega PermissionsMixin a Usuario (requerido por Django Guardian)."""

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('online', '0009_preguntas_archivada_alter_preguntas_categoria'),
    ]

    operations = [
        migrations.AddField(
            model_name='usuario',
            name='is_superuser',
            field=models.BooleanField(
                default=False,
                help_text='Designates that this user has all permissions without explicitly assigning them.',
                verbose_name='superuser status',
            ),
        ),
        migrations.AddField(
            model_name='usuario',
            name='groups',
            field=models.ManyToManyField(
                blank=True,
                help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.',
                related_name='user_set',
                related_query_name='user',
                to='auth.group',
                verbose_name='groups',
            ),
        ),
        migrations.AddField(
            model_name='usuario',
            name='user_permissions',
            field=models.ManyToManyField(
                blank=True,
                help_text='Specific permissions for this user.',
                related_name='user_set',
                related_query_name='user',
                to='auth.permission',
                verbose_name='user permissions',
            ),
        ),
        migrations.RunPython(sincronizar_superusuarios, migrations.RunPython.noop),
    ]
