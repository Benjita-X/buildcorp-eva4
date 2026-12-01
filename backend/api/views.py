from django.conf import settings
from django.db import connection, transaction
from django.db.models import ProtectedError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Activo, Bodega, Categoria, Contratista, Prestamo
from .permissions import PermisoPorRol
from .serializers import (
    ActivoSerializer,
    BodegaSerializer,
    CategoriaSerializer,
    ContratistaSerializer,
    PrestamoSerializer,
)


def obtener_rol_usuario(user) -> str:
    if user.is_superuser or user.is_staff or user.groups.filter(name="Administrador").exists():
        return "Administrador"
    if user.groups.filter(name="Operador").exists():
        return "Operador"
    if user.groups.filter(name="Consulta").exists():
        return "Consulta"
    return "Sin rol"


class HealthCheckView(APIView):
    """Endpoint público de diagnóstico para verificar API, conexión a BD y almacenamiento."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            db_ok = True
        except Exception:
            db_ok = False

        http_status = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
        return Response(
            {
                "status": "ok" if db_ok else "error",
                "database": connection.vendor if db_ok else "unavailable",
                "storage": "s3" if getattr(settings, "USE_S3", False) else "local",
            },
            status=http_status,
        )


class PerfilUsuarioView(APIView):
    """Retorna la identidad y el rol del usuario autenticado por JWT."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response(
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "is_staff": user.is_staff,
                "rol": obtener_rol_usuario(user),
            }
        )


class ProtegidoDeleteMixin:
    """Convierte ProtectedError (FK on_delete=PROTECT) en HTTP 409 Conflict legible."""

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {
                    "detail": (
                        "No se puede eliminar este registro porque tiene elementos relacionados asociados."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class CategoriaViewSet(ProtegidoDeleteMixin, viewsets.ModelViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer
    permission_classes = [PermisoPorRol]
    filterset_fields = ["activa"]
    search_fields = ["nombre", "descripcion"]
    ordering_fields = ["id", "nombre"]


class BodegaViewSet(ProtegidoDeleteMixin, viewsets.ModelViewSet):
    queryset = Bodega.objects.all()
    serializer_class = BodegaSerializer
    permission_classes = [PermisoPorRol]
    filterset_fields = ["activa", "ciudad"]
    search_fields = ["codigo", "nombre", "ciudad"]
    ordering_fields = ["id", "codigo", "nombre"]


class ContratistaViewSet(ProtegidoDeleteMixin, viewsets.ModelViewSet):
    queryset = Contratista.objects.all()
    serializer_class = ContratistaSerializer
    permission_classes = [PermisoPorRol]
    filterset_fields = ["bloqueado"]
    search_fields = ["rut", "razon_social", "email"]
    ordering_fields = ["id", "razon_social"]


class ActivoViewSet(ProtegidoDeleteMixin, viewsets.ModelViewSet):
    queryset = Activo.objects.select_related("categoria", "bodega").all()
    serializer_class = ActivoSerializer
    permission_classes = [PermisoPorRol]
    filterset_fields = ["estado", "categoria", "bodega"]
    search_fields = ["codigo", "nombre", "numero_serie"]
    ordering_fields = ["id", "codigo", "tarifa_diaria"]

    @action(detail=True, methods=["get"], url_path="archivo-url")
    def archivo_url(self, request, pk=None):
        activo = self.get_object()
        if not activo.ficha_archivo:
            return Response(
                {"detail": "Este activo no tiene una ficha técnica adjunta."},
                status=status.HTTP_404_NOT_FOUND,
            )
        url = activo.ficha_archivo.url
        if url.startswith("/"):
            url = request.build_absolute_uri(url)
        return Response(
            {
                "activo_id": activo.id,
                "codigo": activo.codigo,
                "archivo": activo.ficha_archivo.name,
                "url": url,
                "storage": "s3" if getattr(settings, "USE_S3", False) else "local",
            }
        )


class PrestamoViewSet(viewsets.ModelViewSet):
    queryset = Prestamo.objects.select_related("activo", "contratista", "creado_por").all()
    serializer_class = PrestamoSerializer
    permission_classes = [PermisoPorRol]
    filterset_fields = ["estado", "contratista", "activo"]
    search_fields = ["activo__codigo", "activo__nombre", "contratista__razon_social"]
    ordering_fields = ["id", "fecha_entrega", "fecha_compromiso"]

    @transaction.atomic
    def perform_create(self, serializer):
        activo = serializer.validated_data["activo"]
        prestamo = serializer.save(
            creado_por=self.request.user,
            tarifa_aplicada=activo.tarifa_diaria,
        )
        activo.estado = Activo.Estado.EN_USO
        activo.save(update_fields=["estado"])
        return prestamo

    @transaction.atomic
    def perform_update(self, serializer):
        prestamo = serializer.save()
        if prestamo.estado == Prestamo.Estado.DEVUELTO:
            if prestamo.activo.estado == Activo.Estado.EN_USO:
                prestamo.activo.estado = Activo.Estado.DISPONIBLE
                prestamo.activo.save(update_fields=["estado"])
        elif prestamo.estado in (Prestamo.Estado.ACTIVO, Prestamo.Estado.ATRASADO):
            if prestamo.activo.estado == Activo.Estado.DISPONIBLE:
                prestamo.activo.estado = Activo.Estado.EN_USO
                prestamo.activo.save(update_fields=["estado"])

    @transaction.atomic
    def perform_destroy(self, instance):
        activo = instance.activo
        era_activo = instance.estado != Prestamo.Estado.DEVUELTO
        instance.delete()
        if era_activo and activo.estado == Activo.Estado.EN_USO:
            activo.estado = Activo.Estado.DISPONIBLE
            activo.save(update_fields=["estado"])
