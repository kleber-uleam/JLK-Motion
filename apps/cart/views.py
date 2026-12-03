from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from . import services


def _parse_int(valor, defecto=None):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return defecto


def detail(request):
    return render(request, "cart/detail.html", {"cart": services.get_cart_summary(request)})


@require_POST
def add_item(request):
    variante_id = _parse_int(request.POST.get("variant_id"))
    cantidad = _parse_int(request.POST.get("quantity"), 1)

    try:
        services.add_item(request, variante_id, cantidad)
    except services.CartError as error:
        messages.error(request, str(error))
        return redirect("cart:detail")

    messages.success(request, "Producto agregado al carrito.")
    return redirect("cart:detail")


@require_POST
def update_item(request):
    variante_id = _parse_int(request.POST.get("variant_id"))
    cantidad = _parse_int(request.POST.get("quantity"), 0)

    try:
        services.update_quantity(request, variante_id, cantidad)
    except services.CartError as error:
        messages.error(request, str(error))

    return redirect("cart:detail")


@require_POST
def remove_item(request):
    variante_id = _parse_int(request.POST.get("variant_id"))
    if variante_id is not None:
        services.remove_item(request, variante_id)
        messages.success(request, "Producto quitado del carrito.")

    return redirect("cart:detail")
