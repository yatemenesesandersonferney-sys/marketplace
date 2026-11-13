from datetime import date

from django.test import TestCase
from django.urls import reverse

from app_cliente.models import Cliente
from app_envio.models import Envio
from app_pago.models import Pago
from app_pedido.models import Pedido
from app_producto.models import Producto
from app_repartidor.models import Repartidor
from app_usuario.models import Usuario
from app_vendedor.models import Vendedor


class RepartidorViewsTests(TestCase):
    def setUp(self):
        self.repartidor_usuario = Usuario.objects.create_user(
            Correo="repartidor@example.com",
            password="clave-segura-123",
            Nombre="Repartidor Prueba",
            Telefono="3000000000",
            TD="Repartidor",
            Estado="Activo",
            Genero="",
        )
        self.repartidor = Repartidor.objects.create(
            Id_repar=self.repartidor_usuario,
            Tipo_Vehi="Bicicleta",
            Num_Lice="LIC-1",
            Foto_Docu="",
            Foto_Vehi="",
            Veri=1,
            Gana_Totales=0,
        )
        vendedor_usuario = Usuario.objects.create_user(
            Correo="tienda@example.com",
            password="clave-segura-123",
            Nombre="Tienda Prueba",
            Telefono="3010000000",
            TD="Vendedor",
            Estado="Activo",
            Genero="",
        )
        vendedor = Vendedor.objects.create(
            Id_ven=vendedor_usuario,
            Nom_Nego="Tienda Prueba",
            Dire_Nego="Calle 2",
            Foto_Perf="",
        )
        producto = Producto.objects.create(
            Nom="Producto",
            Prec=15000,
            Stock=2,
            Desc_text="Producto",
            Fec_regis=date(2026, 1, 1),
            Meto_pago_preferido="Efectivo",
            Id_ven=vendedor,
        )
        cliente_usuario = Usuario.objects.create_user(
            Correo="cliente@example.com",
            password="clave-segura-123",
            Nombre="Cliente Prueba",
            Telefono="3020000000",
            TD="Cliente",
            Estado="Activo",
            Genero="",
        )
        cliente = Cliente.objects.create(Id_clie=cliente_usuario, Dire="Calle 3")
        pago = Pago.objects.create(Met="Efectivo", Fec=date(2026, 1, 1), Val=15000)
        pedido = Pedido.objects.create(
            Fecha=date(2026, 1, 1),
            Total=15000,
            Estado="Listo",
            Id_clie=cliente,
            Id_pago=pago,
            Codigo_entrega="123456",
        )
        pedido.detalles.create(
            Id_producto=producto,
            Cantidad=1,
            Precio_unitario=15000,
            Subtotal=15000,
        )
        self.envio = Envio.objects.create(
            Distancia_km=2,
            Costo_Envio=6000,
            Direccion_Entrega="Calle 3",
            Id_Pedido=pedido,
            Codigo_paquete="PAQ123",
        )
        self.client.force_login(self.repartidor_usuario)

    def test_panel_muestra_rutas_disponibles(self):
        respuesta = self.client.get(reverse("repartidor:inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Pedidos disponibles")
        self.assertContains(respuesta, "Calle 3")

    def test_solo_un_repartidor_puede_aceptar_un_envio(self):
        self.client.post(reverse("repartidor:aceptar_envio", args=(self.envio.pk,)))
        otro_usuario = Usuario.objects.create_user(
            Correo="otro@example.com",
            password="ClaveMuyFuerte-2026!",
            Nombre="Otro repartidor",
            Telefono="3110000000",
            TD="Repartidor",
            Estado="Activo",
        )
        Repartidor.objects.create(
            Id_repar=otro_usuario,
            Tipo_Vehi="Moto",
            Num_Lice="ABC123",
            Foto_Docu="",
            Foto_Vehi="",
            Veri=1,
            Gana_Totales=0,
            disponible=True,
        )
        self.client.force_login(otro_usuario)
        self.client.post(reverse("repartidor:aceptar_envio", args=(self.envio.pk,)))
        self.envio.refresh_from_db()
        self.assertEqual(self.envio.Id_Repartidor_id, self.repartidor.pk)

    def test_codigo_de_paquete_incorrecto_no_permite_recoger(self):
        self.client.post(reverse("repartidor:aceptar_envio", args=(self.envio.pk,)))
        self.client.post(
            reverse("repartidor:actualizar_estado", args=(self.envio.pk,)),
            {"accion": "recogido", "codigo_paquete": "OTRO99"},
        )
        self.envio.refresh_from_db()
        self.assertEqual(self.envio.Estado_envio, Envio.EstadoEnvio.REPARTIDOR_ASIGNADO)

    def test_reportar_novedad_y_reintentar(self):
        url = reverse("repartidor:actualizar_estado", args=(self.envio.pk,))
        self.client.post(reverse("repartidor:aceptar_envio", args=(self.envio.pk,)))
        self.client.post(url, {"accion": "recogido", "codigo_paquete": "paq123"})
        self.client.post(url, {"accion": "novedad", "motivo": "Cliente ausente"})
        self.envio.refresh_from_db()
        self.assertEqual(self.envio.Estado_envio, Envio.EstadoEnvio.NOVEDAD)
        self.assertEqual(self.envio.Intentos, 1)
        self.assertIn("Cliente ausente", self.envio.Id_Pedido.Motivo_novedad)
        self.client.post(url, {"accion": "reintentar"})
        self.envio.refresh_from_db()
        self.assertEqual(self.envio.Estado_envio, Envio.EstadoEnvio.EN_CAMINO)

    def test_editar_perfil_actualiza_datos_del_repartidor_autenticado(self):
        respuesta = self.client.post(
            reverse("repartidor:editar_perfil"),
            {
                "nombre": "Nombre actualizado",
                "telefono": "3130000000",
                "tipo_vehiculo": "Bicicleta",
            },
        )
        self.assertRedirects(respuesta, reverse("repartidor:inicio"))
        self.repartidor_usuario.refresh_from_db()
        self.repartidor.refresh_from_db()
        self.assertEqual(self.repartidor_usuario.Nombre, "Nombre actualizado")
        self.assertEqual(self.repartidor_usuario.Telefono, "3130000000")
        self.assertEqual(self.repartidor.Tipo_Vehi, "Bicicleta")

    def test_entrega_actualiza_pedido_y_saldos_una_sola_vez(self):
        self.client.post(
            reverse("repartidor:aceptar_envio", args=(self.envio.pk,))
        )
        url = reverse("repartidor:actualizar_estado", args=(self.envio.pk,))
        # El QR de la etiqueta trae "MX|pedido|código".
        respuesta = self.client.post(
            url, {"accion": "recogido", "codigo_paquete": f"MX|{self.envio.Id_Pedido_id}|PAQ123"}
        )
        self.assertRedirects(respuesta, reverse("repartidor:inicio"))
        self.client.post(url, {"accion": "entregado", "codigo_entrega": "000000"})
        self.envio.refresh_from_db()
        self.assertEqual(self.envio.Estado_envio, Envio.EstadoEnvio.EN_CAMINO)
        respuesta = self.client.post(url, {"accion": "entregado", "codigo_entrega": "123456"})
        self.assertRedirects(respuesta, reverse("repartidor:inicio"))
        self.client.post(url, {"accion": "entregado", "codigo_entrega": "123456"})
        self.envio.refresh_from_db()
        self.repartidor.refresh_from_db()
        self.envio.Id_Pedido.refresh_from_db()
        self.assertEqual(self.envio.Estado_envio, Envio.EstadoEnvio.ENTREGADO)
        self.assertEqual(self.envio.Id_Pedido.Estado, "Entregado")
        self.assertEqual(self.repartidor.Gana_Totales, 6000)
        self.assertEqual(Vendedor.objects.get().saldo, 15000)

    def test_panel_muestra_confirmar_entrega_cuando_va_en_camino(self):
        self.client.post(reverse("repartidor:aceptar_envio", args=(self.envio.pk,)))
        url = reverse("repartidor:actualizar_estado", args=(self.envio.pk,))
        self.assertNotContains(self.client.get(reverse("repartidor:inicio")), "¿Ya entregaste el pedido?")
        self.client.post(url, {"accion": "recogido", "codigo_paquete": "PAQ123"})
        self.assertContains(self.client.get(reverse("repartidor:inicio")), "¿Ya entregaste el pedido?")
        self.client.post(url, {"accion": "entregado", "codigo_entrega": "123456"})
        pagina = self.client.get(reverse("repartidor:inicio"))
        self.assertContains(pagina, "Entregas que confirmaste")
        self.assertContains(pagina, "Falta confirmación del cliente")
