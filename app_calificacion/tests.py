from datetime import date

from django.test import TestCase
from django.urls import reverse

from app_calificacion.models import Calificacion
from app_cliente.models import Cliente
from app_envio.models import Envio
from app_pago.models import Pago
from app_pedido.models import Pedido
from app_repartidor.models import Repartidor
from app_usuario.models import Usuario


class CalificacionViewsTests(TestCase):
    def setUp(self):
        cliente_usuario = Usuario.objects.create_user(
            Correo="cliente@example.com",
            password="clave-segura-123",
            Nombre="Cliente Prueba",
            Telefono="3000000000",
            TD="Cliente",
            Estado="Activo",
            Genero="",
        )
        self.cliente = Cliente.objects.create(
            Id_clie=cliente_usuario,
            Dire="Calle 1",
        )
        repartidor_usuario = Usuario.objects.create_user(
            Correo="repartidor@example.com",
            password="clave-segura-123",
            Nombre="Repartidor Prueba",
            Telefono="3010000000",
            TD="Repartidor",
            Estado="Activo",
            Genero="",
        )
        self.repartidor = Repartidor.objects.create(
            Id_repar=repartidor_usuario,
            Tipo_Vehi="Bicicleta",
            Num_Lice="LIC-1",
            Foto_Docu="",
            Foto_Vehi="",
            Veri=1,
            Gana_Totales=0,
        )
        pago = Pago.objects.create(
            Met="Efectivo",
            Fec=date(2026, 1, 1),
            Val=10000,
        )
        self.pedido = Pedido.objects.create(
            Fecha=date(2026, 1, 1),
            Total=10000,
            Estado="Entregado",
            Id_clie=self.cliente,
            Id_pago=pago,
        )
        Envio.objects.create(
            Distancia_km=2,
            Costo_Envio=5000,
            Direccion_Entrega="Calle 1",
            Id_Pedido=self.pedido,
            Id_Repartidor=self.repartidor,
            Estado_envio=Envio.EstadoEnvio.ENTREGADO,
        )
        self.client.force_login(cliente_usuario)

    def test_cliente_puede_calificar_una_entrega_completada(self):
        respuesta = self.client.post(
            reverse("calificacion:crear", args=(self.pedido.pk,)),
            {"Puntuacion": "5", "Comentario": "Entrega excelente"},
        )
        self.assertRedirects(respuesta, reverse("cliente:pedidos"))
        calificacion = Calificacion.objects.get()
        self.assertEqual(calificacion.Puntuacion, 5)
        self.assertEqual(calificacion.Id_repartidor, self.repartidor)

    def test_cliente_no_puede_calificar_dos_veces_el_mismo_pedido(self):
        Calificacion.objects.create(
            Puntuacion=4,
            Comentario="Bien",
            Fecha=date(2026, 1, 1),
            Id_pedido=self.pedido,
            Id_cliente=self.cliente,
            Id_repartidor=self.repartidor,
        )
        respuesta = self.client.get(
            reverse("calificacion:crear", args=(self.pedido.pk,))
        )
        self.assertRedirects(respuesta, reverse("cliente:pedidos"))
        self.assertEqual(Calificacion.objects.count(), 1)
