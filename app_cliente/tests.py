from datetime import date
from decimal import Decimal
from urllib.parse import urlparse

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from app_cliente.models import Cliente
from app_cliente.views import calcular_totales
from app_calificacion.models import OpinionProducto, PuntuacionProducto
from app_envio.models import Envio
from app_pago.models import Pago
from app_pedido.models import Pedido
from app_producto.models import Producto
from app_usuario.models import Usuario
from app_vendedor.models import Vendedor


class ClienteFlowTests(TestCase):
    def setUp(self):
        self.vendedor_usuario = Usuario.objects.create_user(
            Correo="tienda@example.com",
            password="prueba-segura-123",
            Nombre="Tienda Prueba",
            Telefono="3000000000",
            TD="Vendedor",
            Estado="Activo",
            Genero="",
        )
        self.vendedor = Vendedor.objects.create(
            Id_ven=self.vendedor_usuario,
            Nom_Nego="Tienda Prueba",
            Dire_Nego="Calle 1",
            Foto_Perf="",
            verificado=True,
        )
        self.producto = Producto.objects.create(
            Nom="Balón de prueba",
            Prec=Decimal("20000"),
            Stock=5,
            Desc_text="Producto de prueba",
            Fec_regis=date(2026, 1, 1),
            Meto_pago_preferido="Efectivo",
            Id_ven=self.vendedor,
            activo=True,
            categoria="Deportes",
        )
        self.usuario = Usuario.objects.create_user(
            Correo="cliente@example.com",
            password="prueba-segura-123",
            Nombre="Cliente Prueba",
            Telefono="3110000000",
            TD="Cliente",
            Estado="Activo",
            Genero="",
        )
        self.cliente = Cliente.objects.create(
            Id_clie=self.usuario,
            Dire="Carrera 1 # 2-3",
        )

    def test_catalogo_publico_muestra_solo_productos_activos(self):
        respuesta = self.client.get(reverse("inicio_principal"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Balón de prueba")
        self.assertContains(respuesta, "Buscar productos...")

    def test_registro_crea_cliente_y_autentica(self):
        respuesta = self.client.post(
            reverse("cliente:registro"),
            {
                "nombre": "Nueva Persona",
                "correo": "nueva@example.com",
                "telefono": "3001234567",
                "direccion": "Calle 5",
                "contrasena": "clave-segura-123",
            },
        )
        self.assertRedirects(respuesta, reverse("cliente:inicio"))
        nueva = Usuario.objects.get(Correo="nueva@example.com")
        self.assertTrue(nueva.check_password("clave-segura-123"))
        self.assertEqual(nueva.cliente.Dire, "Calle 5")
        self.assertEqual(int(self.client.session["_auth_user_id"]), nueva.pk)

    def test_registro_regresa_a_la_pagina_solicitada(self):
        destino = reverse("cliente:detalle_producto", args=(self.producto.Id_prod,))
        respuesta = self.client.post(
            reverse("cliente:registro"),
            {
                "nombre": "Nueva Persona",
                "correo": "nueva@example.com",
                "telefono": "3001234567",
                "direccion": "Calle 5",
                "contrasena": "clave-segura-123",
                "next": destino,
            },
        )
        self.assertRedirects(respuesta, destino)

    def test_cuenta_bloqueada_no_inicia_sesion(self):
        self.usuario.Estado = "Bloqueado"
        self.usuario.save(update_fields=("Estado",))
        respuesta = self.client.post(
            reverse("usuario:login"),
            {"correo": self.usuario.Correo, "contrasena": "prueba-segura-123"},
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(respuesta, "Esta cuenta no está activa.")

    def test_inicio_de_sesion_con_correo_y_contrasena(self):
        respuesta = self.client.post(
            reverse("usuario:login"),
            {"correo": "CLIENTE@example.com", "contrasena": "prueba-segura-123"},
        )
        self.assertRedirects(respuesta, reverse("inicio_principal"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.usuario.pk)

    def test_agregar_producto_y_confirmar_compra(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.post(
            reverse("cliente:agregar_carrito", args=(self.producto.Id_prod,))
        )
        self.assertRedirects(
            respuesta,
            reverse("cliente:detalle_producto", args=(self.producto.Id_prod,)),
        )
        respuesta = self.client.get(reverse("cliente:carrito"))
        self.assertContains(respuesta, "Realizar pedido")
        respuesta = self.client.post(
            reverse("cliente:confirmar_pago"),
            {"metodo_pago": "Efectivo"},
        )
        pedido = Pedido.objects.get(Id_clie=self.cliente)
        self.assertRedirects(
            respuesta,
            reverse("cliente:pedido_confirmado", args=(pedido.Id_pedido,)),
        )
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.Stock, 4)
        self.assertEqual(pedido.Total, 29800.0)
        self.assertEqual(pedido.Id_pago.Met, "Efectivo")
        self.assertEqual(pedido.detalles.count(), 1)
        self.assertEqual(Envio.objects.get(Id_Pedido=pedido).Costo_Envio, 6000)
        self.assertEqual(self.client.session["carrito"], {})
        respuesta = self.client.post(
            reverse("cliente:opinar_producto", args=(self.producto.Id_prod,)),
            {"Puntuacion": "5", "Comentario": "Excelente producto"},
        )
        self.assertRedirects(
            respuesta,
            reverse("cliente:detalle_producto", args=(self.producto.Id_prod,)),
        )
        self.assertEqual(PuntuacionProducto.objects.get().Puntuacion, 5)
        self.assertEqual(OpinionProducto.objects.get().Comentario, "Excelente producto")

    def test_estrellas_una_vez_y_comentarios_sin_limite(self):
        self._comprar()
        url = reverse("cliente:opinar_producto", args=(self.producto.Id_prod,))
        self.client.post(url, {"Puntuacion": "5", "Comentario": "Muy bueno"})
        # Un segundo intento de cambiar las estrellas se ignora, pero el comentario queda.
        self.client.post(url, {"Puntuacion": "1", "Comentario": "Sigue funcionando"})
        self.client.post(url, {"Comentario": "Lo volvería a comprar"})
        self.assertEqual(PuntuacionProducto.objects.get().Puntuacion, 5)
        self.assertEqual(OpinionProducto.objects.count(), 3)

        respuesta = self.client.get(
            reverse("cliente:detalle_producto", args=(self.producto.Id_prod,))
        )
        self.assertContains(respuesta, "Agrega otro comentario")
        self.assertNotContains(respuesta, 'name="Puntuacion"')
        self.assertEqual(respuesta.context["total_puntuaciones"], 1)

    def test_opinion_vacia_no_se_guarda(self):
        self._comprar()
        url = reverse("cliente:opinar_producto", args=(self.producto.Id_prod,))
        self.client.post(url, {"Comentario": "   "})
        self.assertFalse(OpinionProducto.objects.exists())
        self.assertFalse(PuntuacionProducto.objects.exists())

    def test_cliente_confirma_que_recibio_el_pedido(self):
        self._comprar()
        pedido = Pedido.objects.get()
        url = reverse("cliente:confirmar_recibido", args=(pedido.pk,))
        # Antes de que el repartidor entregue no hay nada que confirmar.
        self.client.post(url)
        pedido.refresh_from_db()
        self.assertIsNone(pedido.Fecha_confirmacion_cliente)

        Pedido.objects.filter(pk=pedido.pk).update(Estado="Entregado")
        seguimiento = reverse("cliente:seguimiento_pedido", args=(pedido.pk,))
        self.assertContains(self.client.get(seguimiento), "¿Ya recibiste tu pedido?")
        self.client.post(url)
        pedido.refresh_from_db()
        self.assertIsNotNone(pedido.Fecha_confirmacion_cliente)
        pagina = self.client.get(seguimiento)
        self.assertNotContains(pagina, "¿Ya recibiste tu pedido?")
        self.assertContains(pagina, "Recibido por ti")

    def test_otro_cliente_no_confirma_pedidos_ajenos(self):
        self._comprar()
        pedido = Pedido.objects.get()
        Pedido.objects.filter(pk=pedido.pk).update(Estado="Entregado")
        otro = Usuario.objects.create_user(
            Correo="otro@example.com", password="prueba-segura-123", Nombre="Otro",
            Telefono="3110000000", TD="Cliente", Estado="Activo", Genero="",
        )
        Cliente.objects.create(Id_clie=otro, Dire="Calle 9")
        self.client.force_login(otro)
        respuesta = self.client.post(reverse("cliente:confirmar_recibido", args=(pedido.pk,)))
        self.assertEqual(respuesta.status_code, 404)

    def test_con_reclamo_abierto_no_se_confirma_el_recibido(self):
        self._comprar()
        pedido = Pedido.objects.get()
        Pedido.objects.filter(pk=pedido.pk).update(Estado="Entregado")
        self.client.post(
            reverse("cliente:abrir_reclamo", args=(pedido.pk,)),
            {"Motivo": "No_entregado", "Descripcion": "No llegó"},
        )
        self.client.post(reverse("cliente:confirmar_recibido", args=(pedido.pk,)))
        pedido.refresh_from_db()
        self.assertIsNone(pedido.Fecha_confirmacion_cliente)

    def test_escudo_de_administracion_en_la_cabecera(self):
        acceso = reverse("administrador:acceso")
        self.assertContains(self.client.get(reverse("inicio_principal")), f'href="{acceso}"')
        self.client.force_login(self.usuario)
        self.assertContains(self.client.get(reverse("inicio_principal")), f'href="{acceso}"')

    def _comprar(self):
        self.client.force_login(self.usuario)
        self.client.post(reverse("cliente:agregar_carrito", args=(self.producto.Id_prod,)))
        self.client.post(reverse("cliente:confirmar_pago"), {"metodo_pago": "Efectivo"})
        return Pedido.objects.get(Id_clie=self.cliente)

    def test_cancelar_pedido_devuelve_stock_y_anula_pago(self):
        pedido = self._comprar()
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.Stock, 4)
        self.client.post(reverse("cliente:cancelar_pedido", args=(pedido.Id_pedido,)))
        pedido.refresh_from_db()
        self.producto.refresh_from_db()
        self.assertEqual(pedido.Estado, "Cancelado")
        self.assertEqual(self.producto.Stock, 5)
        self.assertEqual(pedido.Id_pago.Estado, "Anulado")

    def test_seguimiento_no_muestra_cancelado_como_entregado(self):
        pedido = self._comprar()
        self.client.post(reverse("cliente:cancelar_pedido", args=(pedido.Id_pedido,)))
        respuesta = self.client.get(reverse("cliente:seguimiento_pedido", args=(pedido.Id_pedido,)))
        self.assertContains(respuesta, "Este pedido fue cancelado")
        self.assertFalse(any(paso["completado"] for paso in respuesta.context["linea_tiempo"]))

    def test_compra_notifica_a_la_tienda(self):
        self._comprar()
        self.assertTrue(
            self.vendedor_usuario.notificaciones.filter(Titulo__startswith="Nuevo pedido").exists()
        )

    def test_reclamo_solo_para_pedidos_entregados(self):
        pedido = self._comprar()
        url = reverse("cliente:abrir_reclamo", args=(pedido.Id_pedido,))
        datos = {"Motivo": "Defectuoso", "Descripcion": "Llegó roto"}
        self.client.post(url, datos)
        self.assertFalse(hasattr(Pedido.objects.get(pk=pedido.pk), "reclamo"))
        Pedido.objects.filter(pk=pedido.pk).update(Estado="Entregado")
        self.client.post(url, datos)
        self.assertEqual(Pedido.objects.get(pk=pedido.pk).reclamo.Motivo, "Defectuoso")

    def test_productos_de_tiendas_no_verificadas_no_se_muestran(self):
        self.vendedor.verificado = False
        self.vendedor.save(update_fields=("verificado",))
        respuesta = self.client.get(reverse("inicio_principal"))
        self.assertNotContains(respuesta, "Balón de prueba")

    def test_favoritos_se_guardan_y_filtran(self):
        url = reverse("cliente:favorito", args=(self.producto.Id_prod,))
        respuesta = self.client.post(url, HTTP_ACCEPT="application/json")
        self.assertTrue(respuesta.json()["favorito"])
        self.assertContains(self.client.get(reverse("inicio_principal"), {"favoritos": "1"}), "Balón de prueba")
        self.client.post(url, HTTP_ACCEPT="application/json")
        self.assertNotContains(self.client.get(reverse("inicio_principal"), {"favoritos": "1"}), "Balón de prueba")

    def test_sugerencias_de_busqueda(self):
        respuesta = self.client.get(reverse("cliente:sugerencias"), {"q": "bal"})
        self.assertEqual(respuesta.json()["resultados"][0]["nombre"], "Balón de prueba")

    def test_totales_aplican_iva_y_envio_gratis_desde_cien_mil(self):
        resumen = calcular_totales([{"subtotal": Decimal("100000")}])
        self.assertEqual(resumen["impuestos"], Decimal("19000"))
        self.assertEqual(resumen["costo_envio"], Decimal("0"))
        self.assertEqual(resumen["total"], Decimal("119000"))

    def test_checkout_rechaza_medio_de_pago_no_permitido(self):
        self.client.force_login(self.usuario)
        self.client.post(
            reverse("cliente:agregar_carrito", args=(self.producto.Id_prod,))
        )
        respuesta = self.client.post(
            reverse("cliente:confirmar_pago"),
            {"metodo_pago": "Bitcoin"},
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], reverse("cliente:checkout"))
        self.assertEqual(Pago.objects.count(), 0)

    def test_carrito_permite_sumar_restar_y_eliminar(self):
        self.client.force_login(self.usuario)
        self.client.post(
            reverse("cliente:agregar_carrito", args=(self.producto.Id_prod,))
        )
        self.client.post(
            reverse(
                "cliente:cambiar_cantidad",
                args=(self.producto.Id_prod, "sumar"),
            )
        )
        self.assertEqual(
            self.client.session["carrito"][str(self.producto.Id_prod)],
            2,
        )
        self.client.post(
            reverse(
                "cliente:cambiar_cantidad",
                args=(self.producto.Id_prod, "restar"),
            )
        )
        self.assertEqual(
            self.client.session["carrito"][str(self.producto.Id_prod)],
            1,
        )
        self.client.post(
            reverse("cliente:eliminar_carrito", args=(self.producto.Id_prod,))
        )
        self.assertEqual(self.client.session["carrito"], {})

    def test_compra_anonima_redirige_a_ingresar(self):
        respuesta = self.client.post(
            reverse("cliente:agregar_carrito", args=(self.producto.Id_prod,))
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(respuesta["Location"].startswith(reverse("login")))
        self.assertNotIn("carrito", self.client.session)

    def test_checkout_y_confirmacion_no_permiten_compra_anonima(self):
        for respuesta in (
            self.client.get(reverse("cliente:checkout")),
            self.client.post(
                reverse("cliente:confirmar_pago"),
                {"metodo_pago": "Efectivo"},
            ),
        ):
            self.assertEqual(respuesta.status_code, 302)
            self.assertTrue(
                respuesta["Location"].startswith(reverse("login"))
            )
        self.assertEqual(Pedido.objects.count(), 0)
        self.assertEqual(Pago.objects.count(), 0)

    def test_catalogo_pide_iniciar_sesion_antes_de_enviar_compra(self):
        respuesta = self.client.get(reverse("inicio_principal"))
        self.assertContains(respuesta, "Inicia sesión para comprar")
        self.assertContains(
            respuesta,
            f"{reverse('usuario:login')}?next={reverse('cliente:detalle_producto', args=(self.producto.Id_prod,))}",
        )

    def test_usuario_vendedor_no_puede_abrir_carrito_de_cliente(self):
        self.client.force_login(self.vendedor_usuario)
        respuesta = self.client.get(reverse("cliente:carrito"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], reverse("vendedor:inicio"))

    def test_recuperacion_de_contrasena_envia_enlace_y_cambia_clave(self):
        respuesta = self.client.post(
            reverse("usuario:recuperar"),
            {"correo": self.usuario.Correo},
        )
        self.assertRedirects(respuesta, reverse("usuario:recuperar"))
        self.assertEqual(len(mail.outbox), 1)
        enlace = mail.outbox[0].body.split("visita este enlace: ", 1)[1].strip()
        ruta = urlparse(enlace).path
        respuesta = self.client.get(ruta)
        self.assertEqual(respuesta.status_code, 200)
        respuesta = self.client.post(
            ruta,
            {
                "contrasena": "nueva-clave-segura-456",
                "confirmar": "nueva-clave-segura-456",
            },
        )
        self.assertRedirects(respuesta, reverse("usuario:login"))
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.check_password("nueva-clave-segura-456"))
