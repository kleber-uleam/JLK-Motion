from django.shortcuts import redirect


def home(request):
    """La portada redirige al catálogo."""
    return redirect("catalog:list")
