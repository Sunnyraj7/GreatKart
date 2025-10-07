# carts/context_processors.py
from .models import Cart, Cartitem
from .views import _cart_id

def counter(request):
    cart_count = 0
    if 'admin' in request.path:
        return {}

    try:
        if request.user.is_authenticated:
            cart_items = Cartitem.objects.filter(user=request.user)
        else:
            cart = Cart.objects.filter(cart_id=_cart_id(request)).first()
            if cart:
                cart_items = Cartitem.objects.filter(cart=cart)
            else:
                cart_items = []
        
        for cart_item in cart_items:
            cart_count += cart_item.quantity

    except Exception:
        cart_count = 0

    return dict(cart_count=cart_count)
