from django.conf import settings
from django.db import models


class Categoria(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.CharField(max_length=200, blank=True)
    activa = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"

    def __str__(self) -> str:
        return self.nombre


class Bodega(models.Model):
    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=120)
    ciudad = models.CharField(max_length=80)
    direccion = models.CharField(max_length=180, blank=True)
    activa = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nombre}"


class Contratista(models.Model):
    rut = models.CharField(max_length=12, unique=True)
    razon_social = models.CharField(max_length=150)
    email = models.EmailField()
    telefono = models.CharField(max_length=30, blank=True)
    bloqueado = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["razon_social"]

    def __str__(self) -> str:
        return f"{self.razon_social} ({self.rut})"


class Activo(models.Model):
    class Estado(models.TextChoices):
        DISPONIBLE = "DISPONIBLE", "Disponible"
        EN_USO = "EN_USO", "En uso"
        MANTENIMIENTO = "MANTENIMIENTO", "Mantenimiento"
        BAJA = "BAJA", "Dado de baja"

    codigo = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=140)
    numero_serie = models.CharField(max_length=80, blank=True)
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name="activos",
    )
    bodega = models.ForeignKey(
        Bodega,
        on_delete=models.PROTECT,
        related_name="activos",
    )
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.DISPONIBLE,
    )
    tarifa_diaria = models.DecimalField(max_digits=10, decimal_places=0)
    ficha_archivo = models.FileField(upload_to="activos/", blank=True, null=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nombre}"


class Prestamo(models.Model):
    class Estado(models.TextChoices):
        ACTIVO = "ACTIVO", "Activo"
        DEVUELTO = "DEVUELTO", "Devuelto"
        ATRASADO = "ATRASADO", "Atrasado"

    activo = models.ForeignKey(
        Activo,
        on_delete=models.PROTECT,
        related_name="prestamos",
    )
    contratista = models.ForeignKey(
        Contratista,
        on_delete=models.PROTECT,
        related_name="prestamos",
    )
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="prestamos_creados",
    )
    fecha_entrega = models.DateField()
    fecha_compromiso = models.DateField()
    fecha_devolucion = models.DateField(null=True, blank=True)
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.ACTIVO,
    )
    tarifa_aplicada = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        null=True,
        blank=True,
    )
    observaciones = models.TextField(blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado_en"]
        verbose_name = "Préstamo"
        verbose_name_plural = "Préstamos"

    def __str__(self) -> str:
        return f"Préstamo #{self.pk} - {self.activo.codigo} -> {self.contratista.razon_social}"
