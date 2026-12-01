from datetime import date, timedelta
import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.models import Activo, Bodega, Categoria, Contratista, Prestamo


class Command(BaseCommand):
    help = "Carga grupos de roles, usuarios demo y datos iniciales de BuildCorp de forma idempotente."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            type=str,
            default="",
            help="Contraseña inicial para los usuarios demo (por defecto lee DEMO_PASSWORD del entorno).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        password = (options.get("password") or os.environ.get("DEMO_PASSWORD", "")).strip()
        if not password:
            raise CommandError(
                "Debes indicar una contraseña con --password o definir DEMO_PASSWORD en .env."
            )

        # 1. Roles (Grupos)
        grupo_admin, _ = Group.objects.get_or_create(name="Administrador")
        grupo_operador, _ = Group.objects.get_or_create(name="Operador")
        grupo_consulta, _ = Group.objects.get_or_create(name="Consulta")

        # 2. Usuarios demo
        User = get_user_model()
        usuarios_spec = [
            ("admin", "admin@buildcorp.cl", True, True, grupo_admin),
            ("operador", "operador@buildcorp.cl", False, False, grupo_operador),
            ("consulta", "consulta@buildcorp.cl", False, False, grupo_consulta),
        ]
        for username, email, is_staff, is_superuser, grupo in usuarios_spec:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": email,
                    "is_staff": is_staff,
                    "is_superuser": is_superuser,
                },
            )
            if created:
                user.set_password(password)
                user.save()
            if not user.groups.filter(id=grupo.id).exists():
                user.groups.add(grupo)

        admin_user = User.objects.get(username="admin")

        # 3. Categorías
        cat_elec, _ = Categoria.objects.get_or_create(
            nombre="Herramientas Eléctricas",
            defaults={"descripcion": "Taladros, esmeriles y rotomartillos"},
        )
        cat_med, _ = Categoria.objects.get_or_create(
            nombre="Medición y Nivelación",
            defaults={"descripcion": "Niveles láser y distanciometros"},
        )
        cat_maq, _ = Categoria.objects.get_or_create(
            nombre="Maquinaria Ligera",
            defaults={"descripcion": "Generadores y placas compactadoras"},
        )

        # 4. Bodegas
        bod_central, _ = Bodega.objects.get_or_create(
            codigo="BOD-01",
            defaults={
                "nombre": "Bodega Central Santiago",
                "ciudad": "Santiago",
                "direccion": "Av. Industrial 1450",
            },
        )
        bod_sur, _ = Bodega.objects.get_or_create(
            codigo="BOD-02",
            defaults={
                "nombre": "Bodega Obra Sur",
                "ciudad": "Concepción",
                "direccion": "Ruta 160 Km 12",
            },
        )

        # 5. Contratistas (uno bloqueado para demostrar validación de negocio)
        con_norte, _ = Contratista.objects.get_or_create(
            rut="76111222-3",
            defaults={
                "razon_social": "Constructora Norte SpA",
                "email": "contacto@constructoranorte.cl",
                "telefono": "+56981112223",
                "bloqueado": False,
            },
        )
        Contratista.objects.get_or_create(
            rut="76333444-5",
            defaults={
                "razon_social": "Montajes Andinos Ltda.",
                "email": "operaciones@montajesandinos.cl",
                "telefono": "+56983334445",
                "bloqueado": False,
            },
        )
        Contratista.objects.get_or_create(
            rut="76555666-K",
            defaults={
                "razon_social": "Eléctrica Sur S.A.",
                "email": "cobranzas@electricasur.cl",
                "telefono": "+56985556660",
                "bloqueado": True,
            },
        )

        # 6. Activos
        act_1, _ = Activo.objects.get_or_create(
            codigo="HER-001",
            defaults={
                "nombre": "Rotomartillo Bosch GBH 2-28",
                "numero_serie": "SN-BSH-901",
                "categoria": cat_elec,
                "bodega": bod_central,
                "estado": Activo.Estado.DISPONIBLE,
                "tarifa_diaria": 18000,
            },
        )
        Activo.objects.get_or_create(
            codigo="HER-002",
            defaults={
                "nombre": "Esmeril Angular Makita 9\"",
                "numero_serie": "SN-MKT-402",
                "categoria": cat_elec,
                "bodega": bod_central,
                "estado": Activo.Estado.DISPONIBLE,
                "tarifa_diaria": 12000,
            },
        )
        Activo.objects.get_or_create(
            codigo="MED-001",
            defaults={
                "nombre": "Nivel Láser DeWalt DW088",
                "numero_serie": "SN-DWT-210",
                "categoria": cat_med,
                "bodega": bod_sur,
                "estado": Activo.Estado.DISPONIBLE,
                "tarifa_diaria": 15000,
            },
        )
        Activo.objects.get_or_create(
            codigo="MAQ-001",
            defaults={
                "nombre": "Generador Honda EU30is",
                "numero_serie": "SN-HND-778",
                "categoria": cat_maq,
                "bodega": bod_sur,
                "estado": Activo.Estado.MANTENIMIENTO,
                "tarifa_diaria": 35000,
            },
        )

        # 7. Préstamo inicial (solo si aún no existen préstamos)
        if not Prestamo.objects.exists() and act_1.estado == Activo.Estado.DISPONIBLE:
            hoy = date.today()
            Prestamo.objects.create(
                activo=act_1,
                contratista=con_norte,
                creado_por=admin_user,
                fecha_entrega=hoy,
                fecha_compromiso=hoy + timedelta(days=5),
                estado=Prestamo.Estado.ACTIVO,
                tarifa_aplicada=act_1.tarifa_diaria,
                observaciones="Entrega inicial de demostración en obra.",
            )
            act_1.estado = Activo.Estado.EN_USO
            act_1.save(update_fields=["estado"])

        self.stdout.write(self.style.SUCCESS("Datos iniciales de BuildCorp cargados correctamente."))
