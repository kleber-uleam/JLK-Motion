from django.http import JsonResponse
from django.shortcuts import render

from apps.catalog.models import Product

FEATURED_LIMIT = 3


def landing(request):
    destacados = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .prefetch_related("sizes__size")[:FEATURED_LIMIT]
    )
    return render(request, "core/landing.html", {"featured_products": destacados})


def health(request):
    """Sonda para Render: no consulta la base a propósito."""
    return JsonResponse({"status": "ok"})
