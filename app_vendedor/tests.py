from datetime import date

from django.test import TestCase
from django.urls import reverse

from app_cliente.models import Cliente
from app_pago.models import Pago
from app_pedido.models import Pedido
from app_producto.models import Producto
from app_usuario.models import Usuario
from app_vendedor.models import RetiroDinero, Vendedor


class VendedorViewsTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            Correo="vendedor@example.com",
            password="clave-segura-123",
            Nombre="Vendedor Prueba",
            Telefono="3000000000",
            TD="Vendedor",
            Estado="Activo",
            Genero="",
        )
        self.vendedor = Vendedor.objects.create(
            Id_ven=self.usuario,
            Nom_Nego="Tienda Prueba",
            Dire_Nego="Calle 1",
            Foto_Perf="",
        )
        self.producto = Producto.objects.create(
            Nom="Producto de prueba",
            Prec=12000,
            Stock=3,
            Desc_text="Descripción",
            Fec_regis=date(2026, 1, 1),
            Meto_pago_preferido="Efectivo",
            Id_ven=self.vendedor,
        )
        self.cliente_usuario = Usuario.objects.create_user(
            Correo="cliente@example.com",
            password="clave-segura-123",
            Nombre="Cliente Prueba",
            Telefono="3110000000",
            TD="Cliente",
            Estado="Activo",
            Genero="",
        )
        self.cliente = Cliente.objects.create(
            Id_clie=self.cliente_usuario,
            Dire="Carrera 1",
        )
        self.pago = Pago.objects.create(Met="Efectivo", Fec=date(2026, 1, 1), Val=12000)
        self.pedido = Pedido.objects.create(
            Fecha=date(2026, 1, 1),
            Total=12000,
            Estado="Pendiente",
            Id_clie=self.cliente,
            Id_pago=self.pago,
        )
        self.pedido.detalles.create(
            Id_producto=self.producto,
            Cantidad=1,
            Precio_unitario=12000,
            Subtotal=12000,
        )
        self.client.force_login(self.usuario)

    def test_panel_y_catalogo_del_vendedor_renderizan(self):
        respuesta = self.client.get(reverse("vendedor:inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Tienda Prueba")
        respuesta = self.client.get(reverse("producto:inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Producto de prueba")
        respuesta = self.client.get(reverse("producto:publicar"))
        self.assertEqual(respuesta.status_code, 200)
        respuesta = self.client.get(
            reverse("producto:editar", args=(self.producto.pk,))
        )
        self.assertEqual(respuesta.status_code, 200)

    def test_panel_con_ventas_entregadas_renderiza(self):
        Pedido.objects.filter(pk=self.pedido.pk).update(Estado="Entregado")
        respuesta = self.client.get(reverse("vendedor:inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Más vendidos")

    def test_pedido_de_un_solo_vendedor_puede_marcarse_listo(self):
        respuesta = self.client.post(
            reverse("vendedor:marcar_pedido_listo", args=(self.pedido.pk,))
        )
        self.assertRedirects(respuesta, reverse("vendedor:inicio"))
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.Estado, "Listo")

    def test_pedido_avanza_por_preparacion_y_listo(self):
        url = reverse("vendedor:marcar_pedido_listo", args=(self.pedido.pk,))
        self.client.post(url, {"estado": "Preparando"})
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.Estado, "Preparando")

        self.client.post(url, {"estado": "Listo"})
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.Estado, "Listo")

    def test_editar_negocio_actualiza_solo_sus_datos(self):
        respuesta = self.client.post(
            reverse("vendedor:editar_negocio"),
            {
                "nombre_negocio": "Tienda Actualizada",
                "direccion": "Carrera 12 # 3-4, Bogotá",
                "telefono": "312 000 0000",
            },
        )
        self.assertRedirects(respuesta, reverse("vendedor:inicio"))
        self.vendedor.refresh_from_db()
        self.usuario.refresh_from_db()
        self.assertEqual(self.vendedor.Nom_Nego, "Tienda Actualizada")
        self.assertEqual(self.vendedor.Dire_Nego, "Carrera 12 # 3-4, Bogotá")
        self.assertEqual(self.usuario.Telefono, "3120000000")

    def test_eliminar_producto_con_historial_lo_archiva(self):
        respuesta = self.client.post(
            reverse("producto:eliminar", args=(self.producto.pk,))
        )
        self.assertRedirects(respuesta, reverse("producto:inicio"))
        self.producto.refresh_from_db()
        self.assertFalse(self.producto.activo)

    def test_solicitud_de_retiro_no_supera_el_saldo(self):
        self.vendedor.saldo = 50
        self.vendedor.save(update_fields=("saldo",))
        respuesta = self.client.post(
            reverse("vendedor:solicitar_retiro"),
            {"monto": "100"},
        )
        self.assertEqual(respuesta.status_code, 200)
        self.vendedor.refresh_from_db()
        self.assertEqual(self.vendedor.saldo, 50)
        self.assertEqual(RetiroDinero.objects.count(), 0)
