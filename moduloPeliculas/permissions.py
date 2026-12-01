"""Permisos reutilizables para la API REST."""
from rest_framework import permissions


class EsAdminOSoloLectura(permissions.BasePermission):
    """Cualquiera puede leer; solo los administradores pueden crear, editar o borrar."""

    message = 'Solo un administrador puede modificar este recurso.'

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.admin)


class PermisoObjetoGuardian(permissions.BasePermission):
    """
    Autorización por objeto usando Django Guardian.

    - Lectura (GET): permitida si el objeto ya pasó por el queryset de la vista.
    - Editar (PUT/PATCH): requiere el permiso 'change_<modelo>' sobre ESE objeto.
    - Borrar (DELETE): requiere el permiso 'delete_<modelo>' sobre ESE objeto.

    Los permisos se asignan con guardian.shortcuts.assign_perm cuando se crea
    el objeto (ver signals.py de cada app).
    """

    message = 'No tienes permiso sobre este objeto.'
    acciones = {'PUT': 'change', 'PATCH': 'change', 'DELETE': 'delete'}

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        accion = self.acciones.get(request.method)
        if accion is None:
            return False
        meta = obj._meta
        return request.user.has_perm(f'{meta.app_label}.{accion}_{meta.model_name}', obj)
