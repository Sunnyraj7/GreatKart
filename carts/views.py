from django.shortcuts import render, redirect, get_object_or_404
from carts.models import Cart, Cartitem
from store.models import Product, Variation
from django.core.exceptions import ObjectDoesNotExist
from decimal import Decimal
from django.contrib.auth.decorators import login_required



# Utility function
def _cart_id(request):
    cart = request.session.session_key
    if not cart:
        cart = request.session.create()
    return cart


# Add to cart
def add_cart(request, product_id):
    current_user = request.user
    product = get_object_or_404(Product, id=product_id)   
    
    if current_user.is_authenticated:
        product_variation = []
        if request.method == 'POST':
            for item in request.POST:
                key = item
                value = request.POST[key]
                try:
                    variation = Variation.objects.get(
                        product=product,
                        variation_category__iexact=key,
                        variation_value__iexact=value
                    )
                    product_variation.append(variation)
                except Variation.DoesNotExist:
                    pass

        is_cart_item_exists = Cartitem.objects.filter(product=product, user=current_user).exists()

        if is_cart_item_exists:
            cart_items = Cartitem.objects.filter(product=product, user=current_user)

            ex_var_list = []
            item_ids = []
            for item in cart_items:
                existing_variations = list(item.variations.all())
                ex_var_list.append(existing_variations)
                item_ids.append(item.pk)

            if product_variation in ex_var_list:
                # increase the cart item quantity
                index = ex_var_list.index(product_variation)
                item_id = item_ids[index]
                item = Cartitem.objects.get(product=product, pk=item_id)
                item.quantity += 1
                item.save()
            else:
                # create a new cart item
                item = Cartitem.objects.create(product=product, quantity=1, user=current_user)
                if len(product_variation) > 0:
                    item.variations.clear()
                    item.variations.add(*product_variation)
                item.save()
        else:
            cart_item = Cartitem.objects.create(
                product=product,
                quantity=1,
                user=current_user,
            )
            if len(product_variation) > 0:
                cart_item.variations.clear()
                cart_item.variations.add(*product_variation)
            cart_item.save()

        return redirect('cart')
    
    # if the user is not authenticated
    else:
        product_variation = []
        if request.method == 'POST':
            for item in request.POST:
                key = item
                value = request.POST[key]
                try:
                    variation = Variation.objects.get(
                        product=product,
                        variation_category__iexact=key,
                        variation_value__iexact=value
                    )
                    product_variation.append(variation)
                except Variation.DoesNotExist:
                    pass

        try:
            cart = Cart.objects.get(cart_id=_cart_id(request))
        except Cart.DoesNotExist:
            cart = Cart.objects.create(cart_id=_cart_id(request))
        cart.save()

        is_cart_item_exists = Cartitem.objects.filter(product=product, cart=cart).exists()

        if is_cart_item_exists:
            cart_items = Cartitem.objects.filter(product=product, cart=cart)

            ex_var_list = []
            item_ids = []
            for item in cart_items:
                existing_variations = list(item.variations.all())
                ex_var_list.append(existing_variations)
                item_ids.append(item.pk)

            if product_variation in ex_var_list:
                # increase the cart item quantity
                index = ex_var_list.index(product_variation)
                item_id = item_ids[index]
                item = Cartitem.objects.get(product=product, pk=item_id)
                item.quantity += 1
                item.save()
            else:
                # create a new cart item
                item = Cartitem.objects.create(product=product, quantity=1, cart=cart)
                if len(product_variation) > 0:
                    item.variations.clear()
                    item.variations.add(*product_variation)
                item.save()
        else:
            cart_item = Cartitem.objects.create(
                product=product,
                quantity=1,
                cart=cart,
            )
            if len(product_variation) > 0:
                cart_item.variations.clear()
                cart_item.variations.add(*product_variation)
            cart_item.save()

        return redirect('cart')


# Remove cart item
def remove_cart(request, cart_item_id):
    try:
        if request.user.is_authenticated:
            # Get cart item for logged-in user
            cart_item = get_object_or_404(Cartitem, id=cart_item_id, user=request.user)
        else:
            # Get cart using session cart_id
            cart = Cart.objects.get(cart_id=_cart_id(request))
            cart_item = get_object_or_404(Cartitem, id=cart_item_id, cart=cart)
        
        # Reduce quantity or delete item
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save()
        else:
            cart_item.delete()

    except Cart.DoesNotExist:
        pass
    except Cartitem.DoesNotExist:
        pass

    return redirect('cart')



# Remove entire item
def remove_cart_item(request, cart_item_id):
    try:
        if request.user.is_authenticated:
            # For logged-in users
            cart_item = get_object_or_404(Cartitem, id=cart_item_id, user=request.user)
        else:
            # For guest users
            cart = Cart.objects.get(cart_id=_cart_id(request))
            cart_item = get_object_or_404(Cartitem, id=cart_item_id, cart=cart)
        
        # Delete the cart item completely
        cart_item.delete()
        
    except Cart.DoesNotExist:
        pass
    except Cartitem.DoesNotExist:
        pass

    return redirect('cart')


# Cart Page
def cart(request, total=0, quantity=0, cart_items=None):
    tax = Decimal('0.00')
    grand_total = Decimal('0.00')

    try:
        if request.user.is_authenticated:
            cart_items = Cartitem.objects.filter(user=request.user, is_active=True)
        else:
            cart = Cart.objects.get(cart_id=_cart_id(request))
            cart_items = Cartitem.objects.filter(cart=cart, is_active=True)

        # Calculate totals
        for cart_item in cart_items:
            total += (cart_item.product.price * cart_item.quantity)
            quantity += cart_item.quantity

        total = Decimal(str(total))
        tax = (Decimal('2') * total) / Decimal('100')  # 2% tax
        grand_total = total + tax

    except ObjectDoesNotExist:
        cart_items = []

    context = {
        'total': total,
        'quantity': quantity,
        'cart_items': cart_items,
        'tax': tax,
        'grand_total': grand_total,
    }
    return render(request, 'store/cart.html', context)



#checkout page
@login_required(login_url='login')
def checkout(request, total=0, quantity=0, cart_items=None):
    tax = Decimal('0.00')
    grand_total = Decimal('0.00')

    try:
        if request.user.is_authenticated:
            cart_items = Cartitem.objects.filter(user=request.user, is_active=True)
        else:
            cart = Cart.objects.get(cart_id=_cart_id(request))
            cart_items = Cartitem.objects.filter(cart=cart, is_active=True)

        # Calculate totals
        for cart_item in cart_items:
            total += (cart_item.product.price * cart_item.quantity)
            quantity += cart_item.quantity

        total = Decimal(str(total))
        tax = (Decimal('2') * total) / Decimal('100')  # 2% tax
        grand_total = total + tax

    except ObjectDoesNotExist:
        pass

    context = {
        'total': total,
        'quantity': quantity,
        'cart_items': cart_items,
        'tax': tax,
        'grand_total': grand_total,
    }
    return render(request, 'store/checkout.html', context)
