from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from catalog.models import Product

from .forms import ProductForm, ProductSizeFormSet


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
def product_delete(request, pk):
    producto = get_object_or_404(Product, pk=pk)

    if request.method != "POST":
        return redirect("dashboard:product_list")

    nombre = producto.name
    producto.delete()
    messages.success(request, f"Producto «{nombre}» eliminado.")
    return redirect("dashboard:product_list")
