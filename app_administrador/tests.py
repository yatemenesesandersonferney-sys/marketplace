from django.test import TestCase
from django.urls import reverse

from app_repartidor.models import Repartidor
from app_usuario.models import Usuario
from app_vendedor.models import Vendedor


class AdministradorViewsTests(TestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_user(
            Correo="admin@example.com",
            password="clave-segura-123",
            Nombre="Admin Prueba",
            Telefono="3000000000",
            TD="Administrador",
            Estado="Activo",
            Genero="",
        )
        self.client.force_login(self.admin)
        session = self.client.session
        session["admin_access_granted"] = True
        session.save()

    def test_acceso_admin_solicita_clave_y_no_acepta_una_incorrecta(self):
        cliente = self.client_class()
        url_inicio = reverse("administrador:inicio")
        respuesta = cliente.get(url_inicio)
        self.assertRedirects(
            respuesta,
            f"{reverse('administrador:acceso')}?next=%2Fadministrador%2F",
            fetch_redirect_response=False,
        )

        respuesta = cliente.post(
            reverse("administrador:acceso"),
            {"clave": "00000", "next": url_inicio},
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn("admin_access_granted", cliente.session)
        self.assertContains(respuesta, "La clave de administrador no es correcta.")

        respuesta = cliente.post(
            reverse("administrador:acceso"),
            {"clave": "56071", "next": url_inicio},
        )
        self.assertRedirects(respuesta, url_inicio, fetch_redirect_response=False)
        self.assertTrue(cliente.session["admin_access_granted"])
        respuesta = cliente.get(url_inicio)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Panel de administración")

    def test_acceso_al_panel_no_requiere_usuario_administrador_iniciado(self):
        cliente = self.client_class()
        respuesta = cliente.post(
            reverse("administrador:acceso"),
            {"clave": "56071"},
        )
        self.assertRedirects(
            respuesta,
            reverse("administrador:inicio"),
            fetch_redirect_response=False,
        )
        respuesta = cliente.get(reverse("administrador:inicio"))
        self.assertEqual(respuesta.status_code, 200)

    def test_acceso_admin_bloquea_despues_de_cinco_intentos(self):
        cliente = self.client_class()
        url_acceso = reverse("administrador:acceso")
        for intento in range(5):
            respuesta = cliente.post(url_acceso, {"clave": "incorrecta"})
            if intento < 4:
                self.assertEqual(respuesta.status_code, 200)
            else:
                self.assertEqual(respuesta.status_code, 429)
                self.assertContains(
                    respuesta,
                    "Se alcanzó el límite de 5 intentos",
                    status_code=429,
                )

        respuesta = cliente.post(url_acceso, {"clave": "56071"})
        self.assertEqual(respuesta.status_code, 429)
        self.assertNotIn("admin_access_granted", cliente.session)

    def test_visitar_pagina_de_acceso_no_revoca_la_sesion_autorizada(self):
        respuesta = self.client.get(reverse("administrador:acceso"))
        self.assertRedirects(
            respuesta,
            reverse("administrador:inicio"),
            fetch_redirect_response=False,
        )
        self.assertTrue(self.client.session["admin_access_granted"])

    def test_destino_externo_no_es_aceptado_al_validar_clave(self):
        respuesta = self.client.post(
            reverse("administrador:acceso"),
            {"clave": "56071", "next": "https://example.com"},
        )
        self.assertRedirects(
            respuesta,
            reverse("administrador:inicio"),
            fetch_redirect_response=False,
        )

    def test_panel_administrador_renderiza(self):
        respuesta = self.client.get(reverse("administrador:inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Panel de administración")
        self.assertContains(respuesta, "Solicitudes de retiro")

    def test_panel_admin_sin_autorizacion_redirige_a_validacion_de_clave(self):
        cliente = self.client_class()
        respuesta = cliente.get(reverse("administrador:inicio"))
        self.assertRedirects(
            respuesta,
            f"{reverse('administrador:acceso')}?next=%2Fadministrador%2F",
            fetch_redirect_response=False,
        )

    def test_accion_administrativa_requiere_post(self):
        respuesta = self.client.get(
            reverse("administrador:cambiar_estado_usuario", args=(self.admin.pk,))
        )
        self.assertEqual(respuesta.status_code, 405)

    def test_aprobar_rol_activa_la_cuenta_asociada(self):
        vendedor_usuario = Usuario.objects.create_user(
            Correo="pendiente-vendedor@example.com",
            password="ClaveMuyFuerte-2026!",
            Nombre="Negocio pendiente",
            Telefono="3000000000",
            TD="Vendedor",
            Estado="Pendiente",
        )
        vendedor = Vendedor.objects.create(
            Id_ven=vendedor_usuario,
            Nom_Nego="Negocio pendiente",
            Dire_Nego="Calle 1",
            Foto_Perf="",
        )
        repartidor_usuario = Usuario.objects.create_user(
            Correo="pendiente-driver@example.com",
            password="ClaveMuyFuerte-2026!",
            Nombre="Driver pendiente",
            Telefono="3110000000",
            TD="Repartidor",
            Estado="Pendiente",
        )
        repartidor = Repartidor.objects.create(
            Id_repar=repartidor_usuario,
            Tipo_Vehi="Bicicleta",
            Num_Lice="N/A",
            Foto_Docu="",
            Foto_Vehi="",
            Veri=0,
            Gana_Totales=0,
            disponible=False,
        )

        self.client.post(
            reverse("administrador:verificar_vendedor", args=(vendedor.pk,)),
            {"verificado": "si"},
        )
        self.client.post(
            reverse("administrador:verificar_repartidor", args=(repartidor.pk,)),
            {"verificado": "si"},
        )
        vendedor_usuario.refresh_from_db()
        repartidor_usuario.refresh_from_db()
        self.assertEqual(vendedor_usuario.Estado, "Activo")
        self.assertEqual(repartidor_usuario.Estado, "Activo")

    def test_paneles_operativos_son_accesibles_para_admin(self):
        for nombre_url in (
            "pedido:inicio",
            "envio:inicio",
            "pago:inicio",
            "calificacion:inicio",
        ):
            with self.subTest(panel=nombre_url):
                respuesta = self.client.get(reverse(nombre_url))
                self.assertEqual(respuesta.status_code, 200)
