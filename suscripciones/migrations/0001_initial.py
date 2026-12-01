import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Plan',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=40, unique=True)),
                ('descripcion', models.CharField(blank=True, max_length=200)),
                ('precio', models.PositiveIntegerField(help_text='Precio en pesos chilenos (CLP)')),
                ('duracion_dias', models.PositiveSmallIntegerField(default=30)),
                ('calidad', models.CharField(choices=[('HD', 'HD'), ('FullHD', 'Full HD'), ('4K', '4K + HDR')], default='HD', max_length=10)),
                ('pantallas', models.PositiveSmallIntegerField(default=1, help_text='Pantallas simultáneas')),
                ('activo', models.BooleanField(default=True)),
            ],
            options={
                'ordering': ['precio'],
                'verbose_name_plural': 'planes',
            },
        ),
        migrations.CreateModel(
            name='Suscripcion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('estado', models.CharField(choices=[('pendiente', 'Pendiente de pago'), ('activa', 'Activa'), ('rechazada', 'Pago rechazado'), ('cancelada', 'Cancelada')], default='pendiente', max_length=12)),
                ('renovacion_automatica', models.BooleanField(default=True)),
                ('fecha_inicio', models.DateTimeField(blank=True, null=True)),
                ('fecha_fin', models.DateTimeField(blank=True, null=True)),
                ('creada', models.DateTimeField(auto_now_add=True)),
                ('plan', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='suscripciones', to='suscripciones.plan')),
                ('usuario', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='suscripciones', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-creada'],
                'verbose_name_plural': 'suscripciones',
            },
        ),
        migrations.CreateModel(
            name='Pago',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('monto', models.PositiveIntegerField()),
                ('orden_compra', models.CharField(max_length=26, unique=True)),
                ('token', models.CharField(blank=True, max_length=100, null=True, unique=True)),
                ('url_webpay', models.URLField(blank=True)),
                ('estado', models.CharField(choices=[('iniciado', 'Iniciado'), ('aprobado', 'Aprobado'), ('rechazado', 'Rechazado'), ('anulado', 'Anulado por el usuario'), ('error', 'Error')], default='iniciado', max_length=10)),
                ('codigo_autorizacion', models.CharField(blank=True, max_length=20)),
                ('tarjeta', models.CharField(blank=True, help_text='Últimos 4 dígitos', max_length=4)),
                ('tipo_pago', models.CharField(blank=True, max_length=4)),
                ('respuesta_webpay', models.JSONField(blank=True, null=True)),
                ('creado', models.DateTimeField(auto_now_add=True)),
                ('actualizado', models.DateTimeField(auto_now=True)),
                ('suscripcion', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='pagos', to='suscripciones.suscripcion')),
                ('usuario', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='pagos', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-creado'],
            },
        ),
    ]
