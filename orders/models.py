from decimal import Decimal

from django.conf import settings
from django.db import models


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pendiente", "Pendiente"
        PAID = "pagado", "Pagado"
        SHIPPED = "enviado", "Enviado"
        DELIVERED = "entregado", "Entregado"
        CANCELLED = "cancelado", "Cancelado"

    # Solo se puede cancelar mientras el pedido no llegó al cliente; la
    # reposición de stock es única e idempotente (Task 11).
    CANCELLABLE_STATUSES = (Status.PENDING, Status.PAID, Status.SHIPPED)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders",
        verbose_name="usuario",
    )
    status = models.CharField(
        "estado", max_length=16, choices=Status.choices, default=Status.PENDING
    )
    total = models.DecimalField("total", max_digits=10, decimal_places=2)
    full_name = models.CharField("nombre completo", max_length=120)
    phone = models.CharField("teléfono", max_length=32)
    address = models.TextField("dirección")
    payment_ref = models.CharField("referencia de pago", max_length=16, unique=True)
    created_at = models.DateTimeField("fecha", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "pedido"
        verbose_name_plural = "pedidos"

    def __str__(self):
        return f"{self.payment_ref} · {self.get_status_display()}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name="items", verbose_name="pedido"
    )
    # La FK es la referencia exacta para reponer stock al cancelar; el nombre,
    # la talla y el precio son el snapshot que se muestra aunque el producto
    # se renombre o se borre.
    variant = models.ForeignKey(
        "catalog.ProductSize",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
        verbose_name="variante",
    )
    product_name = models.CharField("producto", max_length=120)
    size_label = models.CharField("talla", max_length=16)
    unit_price = models.DecimalField(
        "precio unitario", max_digits=8, decimal_places=2
    )
    quantity = models.PositiveIntegerField("cantidad")

    class Meta:
        ordering = ["pk"]
        verbose_name = "línea de pedido"
        verbose_name_plural = "líneas de pedido"

    def __str__(self):
        return f"{self.product_name} · {self.size_label} × {self.quantity}"

    @property
    def subtotal(self) -> Decimal:
        return self.unit_price * self.quantity
