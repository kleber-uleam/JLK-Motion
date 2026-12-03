from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from apps.cart import services as cart_services

from .forms import CheckoutForm
from .models import Order
from .services import InsufficientStock, create_order


@login_required
def checkout(request):
    carrito = cart_services.get_cart(request)
    if not carrito:
        messages.info(request, "Tu carrito está vacío. Agregá un producto para continuar.")
        return redirect("cart:detail")

    resumen = cart_services.get_cart_summary(request)

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if not resumen.has_problems and form.is_valid():
            try:
                pedido = create_order(
                    user=request.user, cart=carrito, data=form.shipping_data()
                )
            except InsufficientStock as error:
                # El carrito queda intacto para reintentar con el stock real.
                messages.error(request, str(error))
            else:
                cart_services.clear_cart(request)
                return redirect("orders:confirmation", pk=pedido.pk)
    else:
        form = CheckoutForm()

    return render(
        request,
        "orders/checkout.html",
        {"cart": resumen, "form": form, "blocked": resumen.has_problems},
    )


@login_required
def confirmation(request, pk):
    pedido = get_object_or_404(
        Order.objects.prefetch_related("items"), pk=pk, user=request.user
    )
    return render(request, "orders/confirmation.html", {"order": pedido})


@login_required
def history(request):
    pedidos = Order.objects.filter(user=request.user).prefetch_related("items")
    return render(request, "orders/history.html", {"orders": pedidos})


@login_required
def detail(request, pk):
    pedido = get_object_or_404(
        Order.objects.prefetch_related("items"), pk=pk, user=request.user
    )
    return render(request, "orders/detail.html", {"order": pedido})
