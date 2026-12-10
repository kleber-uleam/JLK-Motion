from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import Category, Product, ProductSize, Size
from apps.orders.models import Order

User = get_user_model()

DEMO_USERNAME = "demo"
DEMO_PASSWORD = "Demo12345!"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Admin12345!"

CATEGORIES = [
    ("Calzado", "calzado"),
    ("Ropa", "ropa"),
    ("Accesorios", "accesorios"),
]

SIZES = [("S", 1), ("M", 2), ("L", 3), ("XL", 4)]

# Precios fijos en USD, uno por producto y en este orden.
# El producto de 69.90 es el único con promoción.
DEMO_PRODUCTS = [
    {
        "name": "Camiseta Dry Run",
        "slug": "camiseta-dry-run",
        "category": "ropa",
        "description": "Camiseta de tejido técnico con secado rápido para entrenar al aire libre.",
        "price": Decimal("49.90"),
        "stock": {"S": 8, "M": 10, "L": 6, "XL": 4},
    },
    {
        "name": "Short Sprint",
        "slug": "short-sprint",
        "category": "ropa",
        "description": "Short liviano con malla interior y bolsillo trasero con cierre.",
        "price": Decimal("59.90"),
        "stock": {"S": 6, "M": 8, "L": 5, "XL": 3},
    },
    {
        "name": "Court Classic",
        "slug": "court-classic",
        "category": "calzado",
        "description": "Zapatilla de cancha con suela de goma y perfil bajo.",
        "price": Decimal("69.90"),
        "promo_price": Decimal("59.90"),
        "stock": {"S": 7, "M": 9, "L": 7, "XL": 5},
    },
    {
        "name": "Buzo Kinetic",
        "slug": "buzo-kinetic",
        "category": "ropa",
        "description": "Buzo de algodón pesado con capucha forrada y puños acanalados.",
        "price": Decimal("79.90"),
        "stock": {"S": 5, "M": 6, "L": 4, "XL": 2},
    },
    {
        "name": "Runner Lite",
        "slug": "runner-lite",
        "category": "calzado",
        "description": "Zapatilla de entrenamiento diario con malla respirable y entresuela suave.",
        "price": Decimal("89.90"),
        "stock": {"S": 6, "M": 0, "L": 4, "XL": 3},
    },
    {
        "name": "Gorra Motion",
        "slug": "gorra-motion",
        "category": "accesorios",
        "description": "Gorra de seis paneles con cierre ajustable y banda interior absorbente.",
        "price": Decimal("99.90"),
        "stock": {"S": 9, "M": 9, "L": 8, "XL": 6},
    },
    {
        "name": "Trail Attack",
        "slug": "trail-attack",
        "category": "calzado",
        "description": "Calzado de trail con tacos profundos y protección en la puntera.",
        "price": Decimal("109.90"),
        "stock": {"S": 4, "M": 5, "L": 3, "XL": 2},
    },
    {
        "name": "Chaqueta Wind Run",
        "slug": "chaqueta-wind-run",
        "category": "ropa",
        "description": "Chaqueta cortaviento plegable con costuras selladas.",
        "price": Decimal("119.90"),
        "stock": {"S": 0, "M": 0, "L": 0, "XL": 0},
    },
    {
        "name": "Runner Pro",
        "slug": "runner-pro",
        "category": "calzado",
        "description": "Zapatilla de competición con placa de carbono y entresuela reactiva.",
        "price": Decimal("129.90"),
        "stock": {"S": 5, "M": 7, "L": 6, "XL": 4},
    },
    {
        "name": "Medias Performance",
        "slug": "medias-performance",
        "category": "accesorios",
        "description": "Pack de tres pares de medias técnicas con soporte en el arco.",
        "price": Decimal("149.90"),
        "stock": {"S": 12, "M": 12, "L": 12, "XL": 12},
    },
    {
        "name": "Mochila Team",
        "slug": "mochila-team",
        "category": "accesorios",
        "description": "Mochila de 25 litros con compartimento para calzado y espalda acolchada.",
        "price": Decimal("159.90"),
        "stock": {"S": 3, "M": 4, "L": 3, "XL": 2},
    },
    {
        "name": "Bolso Duffle Run",
        "slug": "bolso-duffle-run",
        "category": "accesorios",
        "description": "Bolso de fin de semana de 40 litros con correa removible.",
        "price": Decimal("179.90"),
        "stock": {"S": 2, "M": 3, "L": 2, "XL": 1},
    },
]


class Command(BaseCommand):
    help = "Carga el catálogo y los usuarios de demostración."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Borra productos, categorías, tallas y usuarios de demo antes de sembrar.",
        )
        parser.add_argument(
            "--if-empty",
            action="store_true",
            help="Solo siembra si el catálogo está vacío. Pensado para el arranque.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["if_empty"] and Product.objects.exists():
            self.stdout.write("SEMILLA: el catálogo ya tiene datos; no se toca nada.")
            return

        if options["reset"]:
            self._reset()

        categorias = self._categories()
        tallas = self._sizes()

        for datos in DEMO_PRODUCTS:
            producto, _ = Product.objects.get_or_create(
                slug=datos["slug"],
                defaults={
                    "name": datos["name"],
                    "description": datos["description"],
                    "price": datos["price"],
                    "promo_price": datos.get("promo_price"),
                    "category": categorias[datos["category"]],
                },
            )
            for etiqueta, stock in datos["stock"].items():
                ProductSize.objects.get_or_create(
                    product=producto, size=tallas[etiqueta], defaults={"stock": stock}
                )

        self._users()

        self.stdout.write(
            self.style.SUCCESS(
                f"SEMILLA: demo lista con {Product.objects.count()} productos, "
                f"{ProductSize.objects.count()} variantes, "
                f"{Category.objects.count()} categorías."
            )
        )

    def _categories(self):
        categorias = {}
        for nombre, slug in CATEGORIES:
            categorias[slug] = Category.objects.get_or_create(
                slug=slug, defaults={"name": nombre}
            )[0]
        return categorias

    def _sizes(self):
        tallas = {}
        for etiqueta, orden in SIZES:
            tallas[etiqueta] = Size.objects.get_or_create(
                label=etiqueta, defaults={"order": orden}
            )[0]
        return tallas

    def _users(self):
        demo, _ = User.objects.get_or_create(
            username=DEMO_USERNAME,
            defaults={"email": "demo@jlkmotion.com", "first_name": "Cliente"},
        )
        demo.set_password(DEMO_PASSWORD)
        demo.save()

        admin, _ = User.objects.get_or_create(
            username=ADMIN_USERNAME,
            defaults={
                "email": "admin@jlkmotion.com",
                "first_name": "Equipo",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin.is_staff = True
        admin.is_superuser = True
        admin.set_password(ADMIN_PASSWORD)
        admin.save()

    def _reset(self):
        # La demo se reinicia entera: los pedidos de cuentas de visitantes
        # quedarían con variant=None al recrear los productos y ensuciarían el
        # panel. Las cuentas se conservan; sólo se borran sus pedidos.
        Order.objects.all().delete()
        # Orden obligado: Product.category es PROTECT y ProductSize cae con el producto.
        Product.objects.all().delete()
        Category.objects.all().delete()
        Size.objects.all().delete()
        User.objects.filter(username__in=[DEMO_USERNAME, ADMIN_USERNAME]).delete()
