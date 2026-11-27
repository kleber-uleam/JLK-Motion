from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from . import services


def _entero(valor, defecto=None):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return defecto


def cart_detail(request):
    return render(request, "cart/detail.html", {"cart": services.build(request)})


@require_POST
def cart_add(request):
    variante_id = _entero(request.POST.get("variant_id"))
    cantidad = _entero(request.POST.get("quantity"), 1)

    try:
        services.add(request, variante_id, cantidad)
    except services.CartError as error:
        messages.error(request, str(error))
        return redirect("cart:detail")

    messages.success(request, "Producto agregado al carrito.")
    return redirect("cart:detail")


@require_POST
def cart_update(request):
    variante_id = _entero(request.POST.get("variant_id"))
    cantidad = _entero(request.POST.get("quantity"), 0)

    try:
        services.set_quantity(request, variante_id, cantidad)
    except services.CartError as error:
        messages.error(request, str(error))

    return redirect("cart:detail")


@require_POST
def cart_remove(request):
    variante_id = _entero(request.POST.get("variant_id"))
    if variante_id is not None:
        services.remove(request, variante_id)
        messages.success(request, "Producto quitado del carrito.")

    return redirect("cart:detail")
