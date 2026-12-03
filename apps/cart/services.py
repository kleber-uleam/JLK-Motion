from dataclasses import dataclass, field
from decimal import Decimal

from apps.catalog.models import ProductSize

SESSION_KEY = "cart"


class CartError(Exception):
    """Error de carrito con un mensaje listo para mostrar al usuario."""


@dataclass
class CartLine:
    variant_id: int
    product: object | None
    size_label: str
    unit_price: Decimal
    quantity: int
    subtotal: Decimal
    available: int
    problem: str | None = None


@dataclass
class CartSummary:
    lines: list[CartLine] = field(default_factory=list)
    total: Decimal = Decimal("0.00")
    count: int = 0
    has_problems: bool = False


def get_cart(request) -> dict[int, int]:
    """Devuelve {variant_id: cantidad} saneado desde la sesión."""
    crudo = request.session.get(SESSION_KEY) or {}
    carrito = {}
    for clave, cantidad in crudo.items():
        try:
            variante_id = int(clave)
            cantidad = int(cantidad)
        except (TypeError, ValueError):
            continue
        if cantidad > 0:
            carrito[variante_id] = cantidad
    return carrito


def _save_cart(request, carrito):
    request.session[SESSION_KEY] = {str(k): v for k, v in carrito.items()}
    request.session.modified = True


def _stock_message(variante):
    return (
        f"Solo quedan {variante.stock} unidades de "
        f"{variante.product.name} talla {variante.size.label}."
    )


def add_item(request, variant_id: int, quantity: int) -> None:
    if quantity is None or quantity < 1:
        raise CartError("La cantidad debe ser al menos 1.")

    variante = (
        ProductSize.objects.select_related("product", "size")
        .filter(pk=variant_id)
        .first()
    )
    if variante is None or not variante.product.is_active:
        raise CartError("Ese producto ya no está disponible.")

    carrito = get_cart(request)
    total = carrito.get(variante.pk, 0) + quantity
    if total > variante.stock:
        raise CartError(_stock_message(variante))

    carrito[variante.pk] = total
    _save_cart(request, carrito)


def update_quantity(request, variant_id: int, quantity: int) -> None:
    carrito = get_cart(request)
    if variant_id not in carrito:
        raise CartError("Ese producto ya no está en el carrito.")

    if quantity is None or quantity < 1:
        remove_item(request, variant_id)
        return

    variante = (
        ProductSize.objects.select_related("product", "size")
        .filter(pk=variant_id)
        .first()
    )
    if variante is None or not variante.product.is_active:
        raise CartError("Ese producto ya no está disponible.")
    if quantity > variante.stock:
        raise CartError(_stock_message(variante))

    carrito[variant_id] = quantity
    _save_cart(request, carrito)


def remove_item(request, variant_id: int) -> None:
    carrito = get_cart(request)
    carrito.pop(variant_id, None)
    _save_cart(request, carrito)


def clear_cart(request) -> None:
    request.session.pop(SESSION_KEY, None)
    request.session.modified = True


def get_cart_summary(request) -> CartSummary:
    """Arma el carrito contra la base: nunca confía en precios de la sesión."""
    carrito = get_cart(request)
    if not carrito:
        return CartSummary()

    variantes = {
        variante.pk: variante
        for variante in ProductSize.objects.select_related(
            "product", "size"
        ).filter(pk__in=carrito)
    }

    lineas = []
    total = Decimal("0.00")
    unidades = 0
    problemas = False

    for variante_id, cantidad in carrito.items():
        unidades += cantidad
        variante = variantes.get(variante_id)

        if variante is None:
            problemas = True
            lineas.append(
                CartLine(
                    variant_id=variante_id,
                    product=None,
                    size_label="",
                    unit_price=Decimal("0.00"),
                    quantity=cantidad,
                    subtotal=Decimal("0.00"),
                    available=0,
                    problem="Este producto ya no está disponible.",
                )
            )
            continue

        producto = variante.product
        precio = producto.display_price
        problema = None

        if not producto.is_active:
            problema = "Este producto ya no está disponible."
        elif cantidad > variante.stock:
            problema = f"Solo quedan {variante.stock} unidades."

        if problema:
            problemas = True
        else:
            total += precio * cantidad

        lineas.append(
            CartLine(
                variant_id=variante.pk,
                product=producto,
                size_label=variante.size.label,
                unit_price=precio,
                quantity=cantidad,
                subtotal=precio * cantidad,
                available=variante.stock,
                problem=problema,
            )
        )

    return CartSummary(
        lines=lineas, total=total, count=unidades, has_problems=problemas
    )
