from pathlib import Path
import re

from rest_framework import serializers

from .models import Activo, Bodega, Categoria, Contratista, Prestamo

EXTENSIONES_PERMITIDAS = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
TAMANO_MAX_ARCHIVO_BYTES = 5 * 1024 * 1024  # 5 MB
PATRON_RUT = re.compile(r"^\d{7,8}-[\dkK]$")


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nombre", "descripcion", "activa", "creado_en"]
        read_only_fields = ["id", "creado_en"]


class BodegaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Bodega
        fields = ["id", "codigo", "nombre", "ciudad", "direccion", "activa", "creado_en"]
        read_only_fields = ["id", "creado_en"]


class ContratistaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contratista
        fields = ["id", "rut", "razon_social", "email", "telefono", "bloqueado", "creado_en"]
        read_only_fields = ["id", "creado_en"]

    def validate_rut(self, value: str) -> str:
        normalizado = value.strip().upper()
        if not PATRON_RUT.match(normalizado):
            raise serializers.ValidationError(
                "Formato de RUT inválido. Usa sin puntos y con guion, ej: 76123456-K."
            )
        return normalizado


class ActivoSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source="categoria.nombre", read_only=True)
    bodega_nombre = serializers.CharField(source="bodega.nombre", read_only=True)
    ficha_url = serializers.SerializerMethodField()

    class Meta:
        model = Activo
        fields = [
            "id",
            "codigo",
            "nombre",
            "numero_serie",
            "categoria",
            "categoria_nombre",
            "bodega",
            "bodega_nombre",
            "estado",
            "tarifa_diaria",
            "ficha_archivo",
            "ficha_url",
            "creado_en",
        ]
        read_only_fields = ["id", "creado_en", "categoria_nombre", "bodega_nombre", "ficha_url"]

    def get_ficha_url(self, obj: Activo) -> str | None:
        if not obj.ficha_archivo:
            return None
        url = obj.ficha_archivo.url
        request = self.context.get("request")
        if request and url.startswith("/"):
            return request.build_absolute_uri(url)
        return url

    def validate_tarifa_diaria(self, value):
        if value <= 0:
            raise serializers.ValidationError("La tarifa diaria debe ser mayor a 0.")
        return value

    def validate_ficha_archivo(self, archivo):
        if archivo is None:
            return archivo
        ext = Path(archivo.name).suffix.lower()
        if ext not in EXTENSIONES_PERMITIDAS:
            raise serializers.ValidationError(
                f"Extensión no permitida ({ext}). Usa: {', '.join(sorted(EXTENSIONES_PERMITIDAS))}."
            )
        if archivo.size > TAMANO_MAX_ARCHIVO_BYTES:
            raise serializers.ValidationError("El archivo no puede superar los 5 MB.")
        return archivo


class PrestamoSerializer(serializers.ModelSerializer):
    activo_codigo = serializers.CharField(source="activo.codigo", read_only=True)
    activo_nombre = serializers.CharField(source="activo.nombre", read_only=True)
    contratista_nombre = serializers.CharField(source="contratista.razon_social", read_only=True)
    creado_por_username = serializers.CharField(source="creado_por.username", read_only=True, default=None)
    dias_estimados = serializers.SerializerMethodField()
    monto_estimado = serializers.SerializerMethodField()

    class Meta:
        model = Prestamo
        fields = [
            "id",
            "activo",
            "activo_codigo",
            "activo_nombre",
            "contratista",
            "contratista_nombre",
            "creado_por",
            "creado_por_username",
            "fecha_entrega",
            "fecha_compromiso",
            "fecha_devolucion",
            "estado",
            "tarifa_aplicada",
            "dias_estimados",
            "monto_estimado",
            "observaciones",
            "creado_en",
        ]
        read_only_fields = [
            "id",
            "creado_por",
            "creado_por_username",
            "tarifa_aplicada",
            "activo_codigo",
            "activo_nombre",
            "contratista_nombre",
            "dias_estimados",
            "monto_estimado",
            "creado_en",
        ]

    def get_dias_estimados(self, obj: Prestamo) -> int:
        fecha_fin = obj.fecha_devolucion or obj.fecha_compromiso
        delta = (fecha_fin - obj.fecha_entrega).days
        return max(delta, 1)

    def get_monto_estimado(self, obj: Prestamo) -> int:
        tarifa = obj.tarifa_aplicada or obj.activo.tarifa_diaria
        return int(tarifa) * self.get_dias_estimados(obj)

    def validate(self, attrs):
        instance = self.instance
        fecha_entrega = attrs.get("fecha_entrega", getattr(instance, "fecha_entrega", None))
        fecha_compromiso = attrs.get("fecha_compromiso", getattr(instance, "fecha_compromiso", None))
        fecha_devolucion = attrs.get("fecha_devolucion", getattr(instance, "fecha_devolucion", None))
        activo = attrs.get("activo", getattr(instance, "activo", None))
        contratista = attrs.get("contratista", getattr(instance, "contratista", None))

        if fecha_entrega and fecha_compromiso and fecha_compromiso < fecha_entrega:
            raise serializers.ValidationError(
                {"fecha_compromiso": "La fecha de compromiso no puede ser anterior a la fecha de entrega."}
            )

        if fecha_entrega and fecha_devolucion and fecha_devolucion < fecha_entrega:
            raise serializers.ValidationError(
                {"fecha_devolucion": "La fecha de devolución no puede ser anterior a la fecha de entrega."}
            )

        if instance is None:
            if contratista and contratista.bloqueado:
                raise serializers.ValidationError(
                    {"contratista": "El contratista se encuentra bloqueado y no puede recibir herramientas."}
                )
            if activo and activo.estado != Activo.Estado.DISPONIBLE:
                raise serializers.ValidationError(
                    {"activo": f"El activo '{activo.codigo}' no está disponible (estado: {activo.estado})."}
                )

        return attrs
