from rest_framework.permissions import SAFE_METHODS, BasePermission


class PermisoPorRol(BasePermission):
    """
    Control de autorización por rol (grupos de Django):
    - Lectura (GET, HEAD, OPTIONS): cualquier usuario autenticado (Administrador, Operador, Consulta).
    - Escritura (POST, PUT, PATCH): Administrador u Operador (o staff/superuser).
    - Eliminación (DELETE): solo Administrador (o staff/superuser).
    """

    message = "No tienes permisos suficientes para realizar esta operación con tu rol actual."

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return True

        if user.is_superuser or user.is_staff or user.groups.filter(name="Administrador").exists():
            return True

        if request.method in ("POST", "PUT", "PATCH"):
            return user.groups.filter(name="Operador").exists()

        return False
