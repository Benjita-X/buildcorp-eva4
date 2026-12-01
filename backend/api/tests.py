from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from api.models import Activo, Bodega, Categoria, Contratista, Prestamo


class BuildCorpAPITests(APITestCase):
    def setUp(self):
        self.clave_demo = "BuildCorp#Test2026"
        User = get_user_model()

        self.g_admin = Group.objects.create(name="Administrador")
        self.g_operador = Group.objects.create(name="Operador")
        self.g_consulta = Group.objects.create(name="Consulta")

        self.u_admin = User.objects.create_user(
            username="admin_test",
            email="admin@test.cl",
            password=self.clave_demo,
            is_staff=True,
        )
        self.u_admin.groups.add(self.g_admin)

        self.u_operador = User.objects.create_user(
            username="operador_test",
            email="operador@test.cl",
            password=self.clave_demo,
        )
        self.u_operador.groups.add(self.g_operador)

        self.u_consulta = User.objects.create_user(
            username="consulta_test",
            email="consulta@test.cl",
            password=self.clave_demo,
        )
        self.u_consulta.groups.add(self.g_consulta)

        self.categoria = Categoria.objects.create(nombre="Eléctricas", descripcion="Taladros")
        self.bodega = Bodega.objects.create(codigo="BOD-T1", nombre="Central", ciudad="Santiago")
        self.contratista_ok = Contratista.objects.create(
            rut="76123456-K",
            razon_social="Constructora Alfa",
            email="alfa@test.cl",
            bloqueado=False,
        )
        self.contratista_bloqueado = Contratista.objects.create(
            rut="76999888-1",
            razon_social="Moroso SpA",
            email="moroso@test.cl",
            bloqueado=True,
        )
        self.activo_disponible = Activo.objects.create(
            codigo="ACT-001",
            nombre="Taladro Percutor",
            categoria=self.categoria,
            bodega=self.bodega,
            estado=Activo.Estado.DISPONIBLE,
            tarifa_diaria=10000,
        )

    def _obtener_token(self, username: str) -> tuple[str, str]:
        resp = self.client.post(
            reverse("token-obtain-pair"),
            {"username": username, "password": self.clave_demo},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        return resp.data["access"], resp.data["refresh"]

    def _autenticar(self, username: str):
        access, _ = self._obtener_token(username)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    def test_health_check_publico(self):
        resp = self.client.get(reverse("api-health"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["status"], "ok")

    def test_acceso_sin_token_retorna_401(self):
        resp = self.client.get("/api/activos/")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_y_refresh_jwt(self):
        access, refresh = self._obtener_token("admin_test")
        self.assertTrue(access)
        resp_refresh = self.client.post(
            reverse("token-refresh"),
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(resp_refresh.status_code, status.HTTP_200_OK)
        self.assertIn("access", resp_refresh.data)

    def test_autorizacion_por_roles(self):
        # Consulta: puede GET, no puede POST ni DELETE
        self._autenticar("consulta_test")
        self.assertEqual(self.client.get("/api/categorias/").status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.post("/api/categorias/", {"nombre": "Nueva"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.delete(f"/api/categorias/{self.categoria.id}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Operador: puede POST y PATCH, no puede DELETE
        self._autenticar("operador_test")
        post_resp = self.client.post("/api/categorias/", {"nombre": "Medición"}, format="json")
        self.assertEqual(post_resp.status_code, status.HTTP_201_CREATED)
        cat_id = post_resp.data["id"]
        self.assertEqual(
            self.client.patch(f"/api/categorias/{cat_id}/", {"activa": False}, format="json").status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.delete(f"/api/categorias/{cat_id}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Administrador: CRUD completo incluido DELETE
        self._autenticar("admin_test")
        self.assertEqual(
            self.client.put(
                f"/api/categorias/{cat_id}/",
                {"nombre": "Medición Pro", "descripcion": "Láser", "activa": True},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.delete(f"/api/categorias/{cat_id}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_validaciones_negocio_y_protected_error(self):
        self._autenticar("admin_test")

        # RUT inválido
        resp_rut = self.client.post(
            "/api/contratistas/",
            {"rut": "123", "razon_social": "X", "email": "x@x.cl"},
            format="json",
        )
        self.assertEqual(resp_rut.status_code, status.HTTP_400_BAD_REQUEST)

        # Tarifa <= 0
        resp_tarifa = self.client.post(
            "/api/activos/",
            {
                "codigo": "ACT-BAD",
                "nombre": "Malo",
                "categoria": self.categoria.id,
                "bodega": self.bodega.id,
                "tarifa_diaria": 0,
            },
            format="json",
        )
        self.assertEqual(resp_tarifa.status_code, status.HTTP_400_BAD_REQUEST)

        # Préstamo a contratista bloqueado
        hoy = date.today()
        resp_bloq = self.client.post(
            "/api/prestamos/",
            {
                "activo": self.activo_disponible.id,
                "contratista": self.contratista_bloqueado.id,
                "fecha_entrega": str(hoy),
                "fecha_compromiso": str(hoy + timedelta(days=3)),
            },
            format="json",
        )
        self.assertEqual(resp_bloq.status_code, status.HTTP_400_BAD_REQUEST)

        # Fechas invertidas
        resp_fechas = self.client.post(
            "/api/prestamos/",
            {
                "activo": self.activo_disponible.id,
                "contratista": self.contratista_ok.id,
                "fecha_entrega": str(hoy),
                "fecha_compromiso": str(hoy - timedelta(days=1)),
            },
            format="json",
        )
        self.assertEqual(resp_fechas.status_code, status.HTTP_400_BAD_REQUEST)

        # Eliminar categoría con activos asociados -> 409 Conflict
        resp_protect = self.client.delete(f"/api/categorias/{self.categoria.id}/")
        self.assertEqual(resp_protect.status_code, status.HTTP_409_CONFLICT)

    def test_ciclo_vida_prestamo_cambia_estado_activo(self):
        self._autenticar("operador_test")
        hoy = date.today()
        crear = self.client.post(
            "/api/prestamos/",
            {
                "activo": self.activo_disponible.id,
                "contratista": self.contratista_ok.id,
                "fecha_entrega": str(hoy),
                "fecha_compromiso": str(hoy + timedelta(days=4)),
            },
            format="json",
        )
        self.assertEqual(crear.status_code, status.HTTP_201_CREATED)
        prestamo_id = crear.data["id"]

        self.activo_disponible.refresh_from_db()
        self.assertEqual(self.activo_disponible.estado, Activo.Estado.EN_USO)

        # Intentar prestar de nuevo el mismo activo mientras está EN_USO
        duplicado = self.client.post(
            "/api/prestamos/",
            {
                "activo": self.activo_disponible.id,
                "contratista": self.contratista_ok.id,
                "fecha_entrega": str(hoy),
                "fecha_compromiso": str(hoy + timedelta(days=2)),
            },
            format="json",
        )
        self.assertEqual(duplicado.status_code, status.HTTP_400_BAD_REQUEST)

        # Devolver préstamo libera el activo
        devolver = self.client.patch(
            f"/api/prestamos/{prestamo_id}/",
            {"estado": Prestamo.Estado.DEVUELTO, "fecha_devolucion": str(hoy + timedelta(days=2))},
            format="json",
        )
        self.assertEqual(devolver.status_code, status.HTTP_200_OK)
        self.activo_disponible.refresh_from_db()
        self.assertEqual(self.activo_disponible.estado, Activo.Estado.DISPONIBLE)

    def test_password_hasheada_con_argon2_no_texto_plano(self):
        self.u_admin.refresh_from_db()
        self.assertNotEqual(self.u_admin.password, self.clave_demo)
        self.assertNotIn(self.clave_demo, self.u_admin.password)
        self.assertTrue(self.u_admin.password.startswith("argon2$"))
        self.assertTrue(self.u_admin.check_password(self.clave_demo))
