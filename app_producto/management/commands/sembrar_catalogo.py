from pathlib import Path

from django.core.files import File
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from django.utils.text import slugify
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


# Segunda tienda de demostración: tecnología, hogar y artículos variados.
# (nombre, categoría, precio, stock, descripción, más vendido, envío gratis)
PRODUCTOS_VARIADOS = (
    ("Portátil 15,6\" Core i5, 16 GB RAM, 512 GB SSD", "Computadores", 2899000, 8, "Portátil para estudio y trabajo con pantalla Full HD y batería de larga duración.", True, True),
    ("Computador de escritorio Ryzen 5 con monitor 24\"", "Computadores", 3450000, 5, "Equipo completo con teclado y mouse, listo para oficina o diseño.", False, True),
    ("Monitor 27\" Full HD IPS", "Computadores", 789000, 14, "Monitor con bordes delgados, ideal para trabajar con varias ventanas.", False, True),
    ("Teclado y mouse inalámbricos", "Computadores", 119000, 30, "Combo inalámbrico silencioso con receptor USB.", True, False),
    ("Celular Android 6,5\" 128 GB", "Celulares", 1099000, 20, "Celular con cámara triple, batería de 5.000 mAh y carga rápida.", True, True),
    ("Tablet 10\" 64 GB con Wi-Fi", "Celulares", 899000, 12, "Tablet para clases, lectura y entretenimiento.", False, True),
    ("Cargador rápido USB-C 25 W", "Celulares", 59000, 50, "Cargador compacto compatible con la mayoría de celulares.", False, False),
    ("Audífonos inalámbricos con cancelación de ruido", "Audio", 349000, 18, "Audífonos Bluetooth con hasta 30 horas de batería.", True, False),
    ("Parlante Bluetooth resistente al agua", "Audio", 189000, 22, "Parlante portátil para la playa, la piscina o la casa.", False, False),
    ("Televisor Smart TV 50\" 4K", "Audio", 1899000, 7, "Televisor con aplicaciones de streaming y control por voz.", True, True),
    ("Consola de videojuegos con dos controles", "Videojuegos", 2390000, 6, "Consola de última generación con almacenamiento de 1 TB.", True, True),
    ("Control inalámbrico para consola", "Videojuegos", 269000, 15, "Control ergonómico con vibración y batería recargable.", False, False),
    ("Licuadora de 10 velocidades", "Electrodomesticos", 229000, 16, "Vaso de vidrio de 1,5 litros y cuchillas de acero inoxidable.", False, True),
    ("Freidora de aire 4 litros", "Electrodomesticos", 399000, 11, "Cocina con poco aceite, con temporizador y control de temperatura.", True, True),
    ("Cafetera de goteo 12 tazas", "Electrodomesticos", 149000, 19, "Cafetera programable con jarra de vidrio.", False, False),
    ("Silla de oficina ergonómica", "Hogar", 529000, 9, "Silla con soporte lumbar, brazos ajustables y base giratoria.", False, True),
    ("Juego de sábanas doble 200 hilos", "Hogar", 129000, 25, "Sábanas suaves de algodón con funda de almohada.", False, False),
    ("Lámpara LED de escritorio", "Hogar", 79000, 27, "Lámpara con tres tonos de luz y brazo flexible.", False, False),
    ("Tenis urbanos unisex", "Ropa", 219000, 24, "Tenis cómodos para el día a día.", True, False),
    ("Kit de cuidado facial", "Belleza", 98000, 20, "Limpiador, tónico e hidratante para todo tipo de piel.", False, False),
    ("Secador de cabello 2.000 W", "Belleza", 139000, 13, "Secador con dos velocidades y aire frío.", False, False),
    ("Bloques de construcción 500 piezas", "Juguetes", 119000, 17, "Juego de construcción para mayores de 6 años.", False, False),
    ("Cuaderno argollado 5 materias x 3", "Libros", 36000, 60, "Paquete de cuadernos cuadriculados para el colegio o la universidad.", False, False),
    ("Novela bestseller en pasta blanda", "Libros", 59000, 30, "Una de las novelas más vendidas del año.", False, False),
    ("Alimento para perro adulto 8 kg", "Mascotas", 145000, 21, "Alimento balanceado para perros adultos de raza mediana.", True, True),
    ("Cama acolchada para mascota", "Mascotas", 89000, 14, "Cama lavable para perros y gatos pequeños.", False, False),
    ("Taladro percutor inalámbrico 20 V", "Herramientas", 349000, 10, "Incluye dos baterías, cargador y maletín.", False, True),
    ("Juego de destornilladores x 32", "Herramientas", 69000, 26, "Puntas intercambiables para reparaciones en casa.", False, False),
    ("Café colombiano en grano 500 g", "Mercado", 32000, 45, "Café de origen, tostión media.", True, False),
    ("Aceite de oliva extra virgen 1 L", "Mercado", 48000, 33, "Aceite de oliva prensado en frío.", False, False),
)


def _tienda(correo, telefono, nombre_tienda):
    usuario, creado = Usuario.objects.get_or_create(
        Correo=correo,
        defaults={
            "Nombre": "Catálogo de demostración",
            "Telefono": telefono,
            "TD": "Vendedor",
            "Estado": "Activo",
            "Genero": "",
        },
    )
    if creado:
        usuario.set_unusable_password()
        usuario.save(update_fields=("password",))
    vendedor, creada = Vendedor.objects.get_or_create(
        Id_ven=usuario,
        defaults={
            "Nom_Nego": nombre_tienda,
            "Dire_Nego": "Bogotá, Colombia",
            "Foto_Perf": "",
            "verificado": True,
        },
    )
    return vendedor


FOTOS = Path(__file__).resolve().parent / "fotos_catalogo"


def _foto(producto):
    """Copia la foto de demostración al almacenamiento si el producto no tiene una propia."""
    if producto.Foto_url and not producto.Foto_url.name.startswith("productos/catalogo/"):
        return
    origen = FOTOS / f"{slugify(producto.Nom)}.jpg"
    if not origen.exists():
        return
    destino = f"productos/catalogo/{origen.name}"
    if not default_storage.exists(destino):
        with origen.open("rb") as archivo:
            destino = default_storage.save(destino, File(archivo))
    if producto.Foto_url.name != destino:
        producto.Foto_url.name = destino
        producto.save(update_fields=("Foto_url",))


def _publicar(vendedor, productos):
    for nombre, categoria, precio, stock, descripcion, mas_vendido, envio_gratis in productos:
        producto, _ = Producto.objects.update_or_create(
            Id_ven=vendedor,
            Nom=nombre,
            defaults={
                "Prec": precio,
                "Stock": stock,
                "Desc_text": descripcion,
                "Fec_regis": localdate(),
                "Meto_pago_preferido": "Efectivo",
                "activo": True,
                "categoria": categoria,
                "mas_vendido": mas_vendido,
                "envio_gratis": envio_gratis,
            },
        )
        _foto(producto)


class Command(BaseCommand):
    help = "Crea dos tiendas de demostración con productos de todas las categorías."

    def handle(self, *args, **options):
        deportes = _tienda("catalogo@marketexpress.local", "0000000000", "MarketExpress Deportes")
        _publicar(deportes, PRODUCTOS)
        variada = _tienda(
            "catalogo-variado@marketexpress.local", "0000000001", "MarketExpress Tecnología y Hogar"
        )
        _publicar(variada, PRODUCTOS_VARIADOS)
        total = len(PRODUCTOS) + len(PRODUCTOS_VARIADOS)
        self.stdout.write(self.style.SUCCESS(f"Catálogo de demostración: {total} productos listos."))
