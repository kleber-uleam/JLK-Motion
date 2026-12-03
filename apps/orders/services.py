import secrets
from decimal import Decimal

from django.db import transaction
from django.db.models import F

from apps.catalog.models import ProductSize

from .models import Order, OrderItem


class InsufficientStock(Exception):
    """Una línea del pedido no se puede comprar: no hay stock suficiente."""

    def __init__(self, product_name, size_label, available, message=None):
        self.product_name = product_name
        self.size_label = size_label
        self.available = available
        super().__init__(
            message
            or f"Solo quedan {available} unidades de {product_name} talla {size_label}."
        )


def _referencia_de_pago():
    while True:
        referencia = f"JLK-{secrets.token_hex(4).upper()}"
        if not Order.objects.filter(payment_ref=referencia).exists():
            return referencia


@transaction.atomic
def create_order(*, user, cart, data):
    """Crea el pedido completo o no crea nada si una línea no se puede comprar.

    `cart` es {variante_id: cantidad} y `data` trae nombre, teléfono y
    dirección: los precios y totales salen siempre de la base, nunca del
    cliente. El carrito no se vacía aquí; lo hace la vista del checkout.
    """
    if not cart:
        raise ValueError("El carrito está vacío.")

    variantes = {
        variante.pk: variante
        for variante in ProductSize.objects.select_for_update()
        .select_related("product", "size")
        .filter(pk__in=list(cart))
    }

    lineas = []
    total = Decimal("0.00")

    # Validar todas las líneas antes de escribir: si una falla, no queda nada.
    for variante_id, cantidad in cart.items():
        variante = variantes.get(variante_id)
        if variante is None:
            # El checkout bloquea antes estas líneas; el servicio no las acepta.
            raise InsufficientStock(
                "Producto no disponible",
                "",
                0,
                message="Este producto ya no está disponible.",
            )
        if not variante.product.is_active:
            raise InsufficientStock(
                variante.product.name,
                variante.size.label,
                0,
                message="Ese producto ya no está disponible.",
            )
        if variante.stock < cantidad:
            raise InsufficientStock(
                variante.product.name, variante.size.label, variante.stock
            )

        precio = variante.product.display_price
        lineas.append((variante, cantidad, precio))
        total += precio * cantidad

    pedido = Order.objects.create(
        user=user,
        total=total,
        full_name=data["full_name"],
        phone=data["phone"],
        address=data["address"],
        payment_ref=_referencia_de_pago(),
    )

    for variante, cantidad, precio in lineas:
        OrderItem.objects.create(
            order=pedido,
            variant=variante,
            product_name=variante.product.name,
            size_label=variante.size.label,
            unit_price=precio,
            quantity=cantidad,
        )
        ProductSize.objects.filter(pk=variante.pk).update(
            stock=F("stock") - cantidad
        )
        variante.refresh_from_db()

    return pedido
