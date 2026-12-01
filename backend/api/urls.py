from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ActivoViewSet,
    BodegaViewSet,
    CategoriaViewSet,
    ContratistaViewSet,
    PrestamoViewSet,
)

router = DefaultRouter()
router.register("categorias", CategoriaViewSet, basename="categoria")
router.register("bodegas", BodegaViewSet, basename="bodega")
router.register("contratistas", ContratistaViewSet, basename="contratista")
router.register("activos", ActivoViewSet, basename="activo")
router.register("prestamos", PrestamoViewSet, basename="prestamo")

urlpatterns = [
    path("", include(router.urls)),
]
