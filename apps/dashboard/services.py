from django.db import transaction
from django.db.models import F

from apps.catalog.models import ProductSize
from apps.orders.models import Order

# Cambios de estado que ofrece y acepta el panel; un pedido entregado o
# cancelado queda cerrado.
STATUS_TRANSITIONS = {
    Order.Status.PENDING: (
        Order.Status.PAID,
        Order.Status.SHIPPED,
        Order.Status.CANCELLED,
    ),
    Order.Status.PAID: (Order.Status.SHIPPED, Order.Status.CANCELLED),
    Order.Status.SHIPPED: (Order.Status.DELIVERED, Order.Status.CANCELLED),
    Order.Status.DELIVERED: (),
    Order.Status.CANCELLED: (),
}

CLOSED_STATUSES = (Order.Status.DELIVERED, Order.Status.CANCELLED)


def next_statuses(order):
    """Pares (valor, etiqueta) de los estados a los que puede pasar el pedido."""
    return [
        (estado.value, estado.label)
        for estado in STATUS_TRANSITIONS.get(order.status, ())
    ]


@transaction.atomic
def set_order_status(order, new_status):
    """Cambia el estado del pedido y, al cancelar, repone el stock.

    La reposición va siempre por `item.variant_id` (la FK), nunca por nombre de
    producto o talla: un renombre dejaría el stock en la variante equivocada.
    Devuelve los avisos de las líneas cuya variante ya no existe, para que la
    vista los muestre; el servicio no conoce `request`.
    """
    if order.status in CLOSED_STATUSES:
        raise ValueError(
            f"Un pedido {order.get_status_display().lower()} ya no cambia de estado."
        )

    if new_status not in STATUS_TRANSITIONS.get(order.status, ()):
        raise ValueError("Ese cambio de estado no está permitido para este pedido.")

    avisos = []
    if new_status == Order.Status.CANCELLED:
        if order.status not in Order.CANCELLABLE_STATUSES:
            raise ValueError("Este pedido ya no se puede cancelar.")
        for item in order.items.all():
            if item.variant_id is None:
                avisos.append(f"{item.product_name} talla {item.size_label}")
                continue
            ProductSize.objects.filter(pk=item.variant_id).update(
                stock=F("stock") + item.quantity
            )

    order.status = new_status
    order.save(update_fields=["status"])
    return avisos
