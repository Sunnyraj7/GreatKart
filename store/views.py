from django.shortcuts import render, get_object_or_404
from carts.models import Cartitem
from carts.views import _cart_id
from category.models import Category
from .models import Product
from django.core.paginator import Paginator
from django.db.models import Q


def store(request, category_slug=None):
    category = None
    products = None

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = Product.objects.filter(category=category, is_available=True).order_by('-created_date')
    else:
        products = Product.objects.filter(is_available=True).order_by('-created_date')

    # ✅ Apply pagination in both cases
    paginator = Paginator(products, 6)  # Show 6 products per page
    page = request.GET.get('page')
    paged_products = paginator.get_page(page)
    product_count = products.count()

    context = {
        'products': paged_products,
        'product_count': product_count,
    }
    return render(request, 'store/store.html', context)


def product_detail(request, category_slug, product_slug):
    try:
        single_product = Product.objects.get(category__slug=category_slug, slug=product_slug)
        in_cart = Cartitem.objects.filter(cart__cart_id=_cart_id(request), product=single_product).exists()
    except Product.DoesNotExist:
        single_product = None
        in_cart = False

    context = {
        'single_product': single_product,
        'in_cart': in_cart,
    }
    return render(request, 'store/product_detail.html', context)


def search(request):
    products = Product.objects.none()
    product_count = 0

    if 'keyword' in request.GET:
        keyword = request.GET.get('keyword')
        if keyword:
            # ✅ Search both name and description
            products = Product.objects.order_by('-created_date').filter(
                Q(product_name__icontains=keyword) | Q(description__icontains=keyword),
                is_available=True
            )
            product_count = products.count()

    # ✅ Paginate search results too
    paginator = Paginator(products, 6)
    page = request.GET.get('page')
    paged_products = paginator.get_page(page)

    context = {
        'products': paged_products,
        'product_count': product_count,
    }
    return render(request, 'store/store.html', context)
