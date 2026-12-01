from django.db.models.signals import post_save
from django.dispatch import receiver
from guardian.shortcuts import assign_perm

from .models import Resena


@receiver(post_save, sender=Resena)
def permisos_autor_resena(sender, instance, created, **kwargs):
    """El autor de una reseña puede editarla y borrarla (permiso por objeto)."""
    if created:
        assign_perm('moduloPeliculas.change_resena', instance.usuario, instance)
        assign_perm('moduloPeliculas.delete_resena', instance.usuario, instance)
