from decimal import Decimal, InvalidOperation

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Category, Product

PAGE_SIZE = 9


def _parse_decimal(valor):
    try:
        return Decimal(valor)
    except (InvalidOperation, TypeError, ValueError):
        return None


def product_list(request):
    productos = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .prefetch_related("sizes__size")
    )

    q = request.GET.get("q", "").strip()
    if q:
        productos = productos.filter(
            Q(name__icontains=q) | Q(description__icontains=q)
        )

    category = request.GET.get("category", "").strip()
    if category:
        productos = productos.filter(category__slug=category)

    minimo = _parse_decimal(request.GET.get("min", "").strip())
    if minimo is not None:
        productos = productos.filter(price__gte=minimo)

    maximo = _parse_decimal(request.GET.get("max", "").strip())
    if maximo is not None:
        productos = productos.filter(price__lte=maximo)

    page_obj = Paginator(productos, PAGE_SIZE).get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "products": page_obj.object_list,
        "categories": Category.objects.all(),
        "filtros": {
            "q": q,
            "category": category,
            "min": request.GET.get("min", "").strip(),
            "max": request.GET.get("max", "").strip(),
        },
        "hay_filtros": bool(q or category or minimo is not None or maximo is not None),
    }
    return render(request, "catalog/list.html", context)


def product_detail(request, slug):
    producto = get_object_or_404(
        Product.objects.select_related("category").prefetch_related("sizes__size"),
        slug=slug,
        is_active=True,
    )
    return render(request, "catalog/detail.html", {"product": producto})
