from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from apps.catalog.models import Product
from apps.orders.models import Order

from .forms import ProductForm, ProductSizeFormSet
from .services import allowed_transitions, change_order_status


def staff_required(view):
    """Anónimo al login; usuario autenticado sin staff, 403."""

    @wraps(view)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            return HttpResponseForbidden(
                "Sólo el equipo de JLK Motion puede entrar al panel."
            )
        return view(request, *args, **kwargs)

    return _wrapped


@staff_required
def product_list(request):
    productos = Product.objects.select_related("category").prefetch_related(
        "sizes__size"
    )
    return render(
        request, "dashboard/product_list.html", {"products": productos}
    )


@staff_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        formset = ProductSizeFormSet(
            request.POST, request.FILES, prefix="sizes"
        )
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                producto = form.save()
                formset.instance = producto
                formset.save()
            messages.success(request, f"Producto «{producto.name}» creado.")
            return redirect("dashboard:product_list")
    else:
        form = ProductForm()
        formset = ProductSizeFormSet(prefix="sizes")

    return render(
        request,
        "dashboard/product_form.html",
        {"form": form, "formset": formset, "product": None},
    )


@staff_required
def product_update(request, pk):
    producto = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=producto)
        formset = ProductSizeFormSet(
            request.POST, request.FILES, instance=producto, prefix="sizes"
        )
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                form.save()
                formset.save()
            messages.success(
                request, f"Producto «{producto.name}» actualizado."
            )
            return redirect("dashboard:product_list")
    else:
        form = ProductForm(instance=producto)
        formset = ProductSizeFormSet(instance=producto, prefix="sizes")

    return render(
        request,
        "dashboard/product_form.html",
        {"form": form, "formset": formset, "product": producto},
    )


@staff_required
def order_list(request):
    estado = request.GET.get("status", "")
    if estado not in Order.Status.values:
        estado = ""

    pedidos = Order.objects.select_related("user").prefetch_related("items")
    if estado:
        pedidos = pedidos.filter(status=estado)

    return render(
        request,
        "dashboard/order_list.html",
        {
            "orders": pedidos,
            "current_status": estado,
            "statuses": Order.Status.choices,
        },
    )


@staff_required
def order_detail(request, pk):
    pedido = get_object_or_404(
        Order.objects.select_related("user").prefetch_related("items"), pk=pk
    )

    if request.method == "POST":
        nuevo = request.POST.get("status", "")
        if nuevo not in Order.Status.values:
            messages.error(request, "Ese estado no existe.")
        else:
            try:
                avisos = change_order_status(pedido, nuevo)
            except ValueError as error:
                messages.error(request, str(error))
            else:
                messages.success(
                    request,
                    f"Pedido {pedido.payment_ref} pasó a "
                    f"«{pedido.get_status_display().lower()}».",
                )
                if avisos:
                    messages.warning(
                        request,
                        "No se repuso el stock de: " + ", ".join(avisos) + ".",
                    )
        return redirect("dashboard:order_detail", pk=pedido.pk)

    return render(
        request,
        "dashboard/order_detail.html",
        {"order": pedido, "transitions": allowed_transitions(pedido)},
    )


@staff_required
def product_delete(request, pk):
    producto = get_object_or_404(Product, pk=pk)

    if request.method != "POST":
        return redirect("dashboard:product_list")

    nombre = producto.name
    producto.delete()
    messages.success(request, f"Producto «{nombre}» eliminado.")
    return redirect("dashboard:product_list")
