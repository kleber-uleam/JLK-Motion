from django.shortcuts import redirect


def home(request):
    """La portada redirige al catálogo mientras exista la ruta literal."""
    return redirect("/catalogo/")
