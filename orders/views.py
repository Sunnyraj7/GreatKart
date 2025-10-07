from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import OrderForm
from .models import Order
from carts.models import Cartitem
from decimal import Decimal
import datetime


# ---------- Payments View ----------
@login_required(login_url='login')
def payments(request):
    return render(request, 'orders/payments.html')


# ---------- Place Order View ----------
@login_required(login_url='login')
def place_order(request):
    current_user = request.user

    # Fetch user's cart items
    cart_items = Cartitem.objects.filter(user=current_user)
    if not cart_items.exists():
        messages.warning(request, "Your cart is empty.")
        return redirect('store')

    total = Decimal('0.00')
    quantity = 0
    for cart_item in cart_items:
        total += cart_item.product.price * cart_item.quantity
        quantity += cart_item.quantity

    tax = (2 * total) / 100
    grand_total = total + tax

    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            # Save order instance
            order = Order()
            order.user = current_user
            order.first_name = form.cleaned_data['first_name']
            order.last_name = form.cleaned_data['last_name']
            order.phone = form.cleaned_data['phone']
            order.email = form.cleaned_data['email']
            order.address_line_1 = form.cleaned_data['address_line_1']
            order.address_line_2 = form.cleaned_data['address_line_2']
            order.country = form.cleaned_data['country']
            order.state = form.cleaned_data['state']
            order.city = form.cleaned_data['city']
            order.order_note = form.cleaned_data['order_note']
            order.order_total = grand_total
            order.tax = tax
            order.ip = get_client_ip(request)
            order.is_ordered = False
            order.save()

            # Generate order number (YYYYMMDD + ID)
            current_date = datetime.date.today().strftime("%Y%m%d")
            order.order_number = f"{current_date}{order.id}"  # type: ignore
            order.save()

            # Fetch order again for rendering
            context = {
                'form': form,
                'order': order,
                'cart_items': cart_items,
                'total': total,
                'tax': tax,
                'grand_total': grand_total,
            }
            return render(request, 'orders/payments.html', context)

        else:
            messages.error(request, "Please correct the errors below.")
            context = {
                'form': form,
                'cart_items': cart_items,
                'total': total,
                'tax': tax,
                'grand_total': grand_total,
            }
            return render(request, 'store/checkout.html', context)

    else:
        # GET request → show checkout form
        form = OrderForm()
        context = {
            'form': form,
            'cart_items': cart_items,
            'total': total,
            'tax': tax,
            'grand_total': grand_total,
        }
        return render(request, 'store/checkout.html', context)



def get_client_ip(request):
    """Get client IP safely."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0]
    return request.META.get('REMOTE_ADDR')