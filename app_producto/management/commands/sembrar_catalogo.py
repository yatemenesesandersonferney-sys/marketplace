from django.core.management.base import BaseCommand
from django.utils.timezone import localdate

from app_producto.models import Producto
from app_usuario.models import Usuario
from app_vendedor.models import Vendedor


PRODUCTOS = (
    (
        "Coderas acolchadas de voleibol",
        "Deportes",
        45000,
        30,
        "Protección cómoda y flexible para entrenamientos y partidos.",
        True,
        False,
    ),
    (
        "Red de voleibol reforzada",
        "Deportes",
        185000,
        12,
        "Red resistente para juego recreativo y entrenamiento.",
        True,
        True,
    ),
    (
        "Balón de voleibol profesional",
        "Deportes",
        125000,
        20,
        "Balón de voleibol para prácticas y competencias.",
        True,
        False,
    ),
    (
        "Rodilleras deportivas acolchadas",
        "Deportes",
        58000,
        25,
        "Soporte y protección para movimientos de alto impacto.",
        False,
        True,
    ),
    (
        "Proteína whey sabor vainilla",
        "Suplementos",
        159000,
        18,
        "Suplemento de proteína en polvo para complementar tu rutina.",
        True,
        False,
    ),
    (
        "Creatina monohidratada",
        "Suplementos",
        89000,
        22,
        "Creatina monohidratada en presentación para entrenamiento.",
        False,
        True,
    ),
    (
        "Barras de proteína x 6",
        "Suplementos",
        42000,
        40,
        "Paquete de barras para llevar a tus entrenamientos.",
        False,
        False,
    ),
    (
        "Camiseta deportiva transpirable",
        "Ropa",
        69000,
        35,
        "Camiseta liviana para entrenar con comodidad.",
        True,
        False,
    ),
    (
        "Pantaloneta deportiva",
        "Ropa",
        55000,
        28,
        "Pantaloneta flexible para actividad física.",
        False,
        True,
    ),
    (
        "Medias deportivas de compresión",
        "Ropa",
        36000,
        32,
        "Medias cómodas para uso deportivo.",
        False,
        False,
    ),
    (
        "Botella deportiva reutilizable",
        "Accesorios",
        39000,
        45,
        "Botella reutilizable para hidratarte durante el día.",
        False,
        True,
    ),
    (
        "Bolso deportivo multiuso",
        "Accesorios",
        98000,
        15,
        "Bolso espacioso para llevar ropa y accesorios deportivos.",
        True,
        False,
    ),
)


class Command(BaseCommand):
    help = "Crea un vendedor de demostración y 12 productos para el catálogo."

    def handle(self, *args, **options):
        usuario, creado = Usuario.objects.get_or_create(
            Correo="catalogo@marketexpress.local",
            defaults={
                "Nombre": "Catálogo de demostración",
                "Telefono": "0000000000",
                "TD": "Vendedor",
                "Estado": "Activo",
                "Genero": "",
            },
        )
        if creado:
            usuario.set_unusable_password()
            usuario.save(update_fields=("password",))

        vendedor, _ = Vendedor.objects.get_or_create(
            Id_ven=usuario,
            defaults={
                "Nom_Nego": "MarketExpress Deportes",
                "Dire_Nego": "Bogotá, Colombia",
                "Foto_Perf": "",
            },
        )

        for nombre, categoria, precio, stock, descripcion, mas_vendido, envio_gratis in PRODUCTOS:
            Producto.objects.update_or_create(
                Id_ven=vendedor,
                Nom=nombre,
                defaults={
                    "Prec": precio,
                    "Stock": stock,
                    "Desc_text": descripcion,
                    "Foto_url": "",
                    "Fec_regis": localdate(),
                    "Meto_pago_preferido": "Efectivo",
                    "activo": True,
                    "categoria": categoria,
                    "mas_vendido": mas_vendido,
                    "envio_gratis": envio_gratis,
                },
            )

        self.stdout.write(self.style.SUCCESS("Catálogo de demostración: 12 productos listos."))
