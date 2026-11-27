from .services import get_cart


def cart_count(request):
    if not hasattr(request, "session"):
        return {"cart_count": 0}
    return {"cart_count": sum(get_cart(request).values())}
