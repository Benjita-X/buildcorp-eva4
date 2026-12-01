from django.contrib import admin

from .models import Activo, Bodega, Categoria, Contratista, Prestamo


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "activa", "creado_en")
    search_fields = ("nombre",)
    list_filter = ("activa",)


@admin.register(Bodega)
class BodegaAdmin(admin.ModelAdmin):
    list_display = ("id", "codigo", "nombre", "ciudad", "activa")
    search_fields = ("codigo", "nombre", "ciudad")
    list_filter = ("activa", "ciudad")


@admin.register(Contratista)
class ContratistaAdmin(admin.ModelAdmin):
    list_display = ("id", "rut", "razon_social", "email", "bloqueado")
    search_fields = ("rut", "razon_social", "email")
    list_filter = ("bloqueado",)


@admin.register(Activo)
class ActivoAdmin(admin.ModelAdmin):
    list_display = ("id", "codigo", "nombre", "categoria", "bodega", "estado", "tarifa_diaria")
    search_fields = ("codigo", "nombre", "numero_serie")
    list_filter = ("estado", "categoria", "bodega")


@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = ("id", "activo", "contratista", "estado", "fecha_entrega", "fecha_compromiso")
    search_fields = ("activo__codigo", "contratista__razon_social")
    list_filter = ("estado",)
