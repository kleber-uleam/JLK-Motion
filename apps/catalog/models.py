from decimal import Decimal

from django.db import models


class Category(models.Model):
    name = models.CharField("nombre", max_length=80, unique=True)
    slug = models.SlugField("slug", max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "categoría"
        verbose_name_plural = "categorías"

    def __str__(self):
        return self.name


FALLBACK_IMAGES = {
    "calzado": "img/fallback/calzado.jpg",
    "ropa": "img/fallback/ropa.jpg",
    "accesorios": "img/fallback/accesorios.jpg",
}
DEFAULT_FALLBACK_IMAGE = "img/fallback/producto.jpg"


class Size(models.Model):
    label = models.CharField("etiqueta", max_length=16, unique=True)
    order = models.PositiveIntegerField("orden", default=0)

    class Meta:
        ordering = ["order", "label"]
        verbose_name = "talla"
        verbose_name_plural = "tallas"

    def __str__(self):
        return self.label


class Product(models.Model):
    name = models.CharField("nombre", max_length=120)
    slug = models.SlugField("slug", max_length=120, unique=True)
    description = models.TextField("descripción", blank=True)
    price = models.DecimalField("precio", max_digits=8, decimal_places=2)
    promo_price = models.DecimalField(
        "precio de promoción", max_digits=8, decimal_places=2, null=True, blank=True
    )
    image = models.FileField("imagen", upload_to="products/", blank=True)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products", verbose_name="categoría"
    )
    is_active = models.BooleanField("activo", default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "producto"
        verbose_name_plural = "productos"

    def __str__(self):
        return self.name

    @property
    def display_price(self) -> Decimal:
        """Precio vigente: la promoción solo si existe y es menor al precio."""
        if self.promo_price is not None and self.promo_price < self.price:
            return self.promo_price
        return self.price

    @property
    def is_sold_out(self) -> bool:
        """Sin variantes o con todas las tallas en stock 0."""
        return not any(variante.available for variante in self.sizes.all())

    @property
    def fallback_image(self) -> str:
        """Imagen estática de respaldo según la categoría del producto."""
        return FALLBACK_IMAGES.get(self.category.slug, DEFAULT_FALLBACK_IMAGE)


class ProductSize(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="sizes", verbose_name="producto"
    )
    size = models.ForeignKey(
        Size, on_delete=models.PROTECT, related_name="variants", verbose_name="talla"
    )
    stock = models.PositiveIntegerField("stock", default=0)

    class Meta:
        unique_together = ("product", "size")
        ordering = ["size__order", "size__label"]
        verbose_name = "variante"
        verbose_name_plural = "variantes"

    def __str__(self):
        return f"{self.product.name} · {self.size.label}"

    @property
    def available(self) -> bool:
        return self.stock > 0
