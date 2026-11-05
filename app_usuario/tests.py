from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image

from app_repartidor.models import Repartidor
from app_usuario.models import Usuario
from app_vendedor.models import Vendedor


class UsuarioViewsTests(TestCase):
    def test_usuario_autenticado_se_dirige_a_su_panel_por_rol(self):
        vendedor = Usuario.objects.create_user(
            Correo="vendedor@example.com",
            password="clave-segura-123",
            Nombre="Vendedor Prueba",
            Telefono="3000000000",
            TD="Vendedor",
            Estado="Activo",
            Genero="",
        )
        self.client.force_login(vendedor)

        respuesta = self.client.get(reverse("usuario:login"))

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], reverse("vendedor:inicio"))


class RegistroYAccesoTests(TestCase):
    @staticmethod
    def imagen(nombre="documento.png"):
        contenido = BytesIO()
        Image.new("RGB", (2, 2), color="blue").save(contenido, format="PNG")
        return SimpleUploadedFile(
            nombre,
            contenido.getvalue(),
            content_type="image/png",
        )

    def test_registra_vendedor_pendiente_con_documento_privado(self):
        with TemporaryDirectory() as directorio:
            with override_settings(PRIVATE_MEDIA_ROOT=Path(directorio)):
                respuesta = self.client.post(
                    reverse("register"),
                    {
                        "role": "vendedor",
                        "nombre_negocio": "Mercado Central",
                        "nit_rut": "900123456-7",
                        "calle": "Calle 10",
                        "numero": "12-34",
                        "ciudad": "Bogotá",
                        "telefono": "300 000 0000",
                        "correo": "tienda@example.com",
                        "contrasena": "ClaveMuyFuerte-2026!",
                        "rut_imagen": self.imagen("rut.png"),
                    },
                )

                self.assertRedirects(respuesta, reverse("usuario:login"))
                usuario = Usuario.objects.get(Correo="tienda@example.com")
                vendedor = Vendedor.objects.get(pk=usuario.pk)
                self.assertEqual(usuario.TD, "Vendedor")
                self.assertEqual(usuario.Estado, "Pendiente")
                self.assertTrue(usuario.check_password("ClaveMuyFuerte-2026!"))
                self.assertNotEqual(usuario.password, "ClaveMuyFuerte-2026!")
                self.assertFalse(vendedor.verificado)
                self.assertTrue(vendedor.rut_foto_url.startswith("/usuario/documentos/"))
                self.assertEqual(len(list(Path(directorio).rglob("*.png"))), 1)

                respuesta_login = self.client.post(
                    reverse("login"),
                    {
                        "correo": "tienda@example.com",
                        "contrasena": "ClaveMuyFuerte-2026!",
                    },
                )
                self.assertEqual(respuesta_login.status_code, 200)
                self.assertContains(
                    respuesta_login,
                    "Tu cuenta está en revisión. Te avisaremos cuando sea aprobada.",
                )
                self.assertNotIn("_auth_user_id", self.client.session)

    def test_registra_repartidor_pendiente_y_exige_placa_si_aplica(self):
        respuesta = self.client.post(
            reverse("register"),
            {
                "role": "repartidor",
                "nombre": "Repartidor de prueba",
                "telefono": "3110000000",
                "correo": "repartidor@example.com",
                "contrasena": "ClaveMuyFuerte-2026!",
                "documento_imagen": self.imagen("cedula.png"),
                "tipo_vehiculo": "moto",
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "La placa es obligatoria para este vehículo.")
        self.assertFalse(Usuario.objects.filter(Correo="repartidor@example.com").exists())

        with TemporaryDirectory() as directorio:
            with override_settings(PRIVATE_MEDIA_ROOT=Path(directorio)):
                respuesta = self.client.post(
                    reverse("register"),
                    {
                        "role": "repartidor",
                        "nombre": "Repartidor de prueba",
                        "telefono": "3110000000",
                        "correo": "repartidor@example.com",
                        "contrasena": "ClaveMuyFuerte-2026!",
                        "documento_imagen": self.imagen("cedula.png"),
                        "tipo_vehiculo": "moto",
                        "placa": "ABC123",
                        "licencia_imagen": self.imagen("licencia.png"),
                        "soat_imagen": self.imagen("soat.png"),
                    },
                )
                self.assertRedirects(respuesta, reverse("usuario:login"))
                usuario = Usuario.objects.get(Correo="repartidor@example.com")
                repartidor = Repartidor.objects.get(pk=usuario.pk)
                self.assertEqual(usuario.TD, "Repartidor")
                self.assertEqual(usuario.Estado, "Pendiente")
                self.assertEqual(repartidor.Num_Lice, "ABC123")
                self.assertTrue(repartidor.Foto_Soat.startswith("/usuario/documentos/"))
                self.assertFalse(repartidor.disponible)

    def test_ruta_vendedor_redirige_al_panel_del_rol_autenticado(self):
        cliente = Usuario.objects.create_user(
            Correo="cliente@example.com",
            password="ClaveMuyFuerte-2026!",
            Nombre="Cliente",
            Telefono="3000000000",
            TD="Cliente",
            Estado="Activo",
        )
        self.client.force_login(cliente)

        respuesta = self.client.get(reverse("vendedor:inicio"))

        self.assertRedirects(respuesta, reverse("inicio_principal"))

    def test_ruta_vendedor_no_permite_cuenta_pendiente(self):
        vendedor = Usuario.objects.create_user(
            Correo="pendiente@example.com",
            password="ClaveMuyFuerte-2026!",
            Nombre="Vendedor",
            Telefono="3000000000",
            TD="Vendedor",
            Estado="Pendiente",
        )
        self.client.force_login(vendedor)

        respuesta = self.client.get(reverse("vendedor:inicio"))

        self.assertRedirects(respuesta, reverse("usuario:login"))

    def test_login_con_clave_incorrecta_muestra_mensaje(self):
        Usuario.objects.create_user(
            Correo="cliente-login@example.com",
            password="ClaveMuyFuerte-2026!",
            Nombre="Cliente",
            Telefono="3000000000",
            TD="Cliente",
            Estado="Activo",
        )

        respuesta = self.client.post(
            reverse("login"),
            {
                "correo": "cliente-login@example.com",
                "contrasena": "incorrecta",
            },
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(
            respuesta,
            "El correo o la contraseña no son correctos.",
        )
