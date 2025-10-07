from django.contrib import admin
from .models import Order, OrderProduct, Payment


# ====================== INLINE ======================
class OrderProductInline(admin.TabularInline):
    model = OrderProduct
    extra = 0
    readonly_fields = ('product', 'quantity', 'product_price', 'ordered', 'created_at')
    can_delete = False
    show_change_link = True


# ====================== ORDER ADMIN ======================
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_number', 'user', 'full_name', 'order_total', 'status',
        'is_ordered', 'created_at'
    )
    list_filter = ('status', 'is_ordered', 'created_at')
    search_fields = (
        'order_number', 'first_name', 'last_name', 'email', 'phone'
    )
    readonly_fields = ('created_at', 'updated_at', 'order_number', 'order_total', 'tax')
    ordering = ('-created_at',)
    inlines = [OrderProductInline]

    fieldsets = (
        ("Customer Details", {
            'fields': ('user', 'first_name', 'last_name', 'phone', 'email')
        }),
        ("Address Information", {
            'fields': ('address_line_1', 'address_line_2', 'city', 'state', 'country')
        }),
        ("Order Details", {
            'fields': ('order_number', 'order_total', 'tax', 'status', 'order_note', 'is_ordered')
        }),
        ("System Info", {
            'fields': ('ip', 'created_at', 'updated_at')
        }),
    )

    @admin.display(description="Customer Name")
    def full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"


# ====================== ORDER PRODUCT ADMIN ======================
@admin.register(OrderProduct)
class OrderProductAdmin(admin.ModelAdmin):
    list_display = (
        'order', 'product', 'user', 'quantity', 'product_price',
        'ordered', 'created_at'
    )
    list_filter = ('ordered', 'created_at')
    search_fields = (
        'product__product_name', 'order__order_number', 'user__username'
    )
    readonly_fields = ('created_at', 'updated_at', 'total_price')
    ordering = ('-created_at',)

    fieldsets = (
        ("Basic Info", {
            'fields': ('order', 'user', 'product', 'quantity', 'product_price')
        }),
        ("Payment & Status", {
            'fields': ('payment', 'ordered')
        }),
        ("Additional Info", {
            'fields': ('color', 'size', 'variations', 'created_at', 'updated_at')
        }),
    )


# ====================== PAYMENT ADMIN ======================
@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'payment_id', 'user', 'payment_method', 'amount_paid',
        'status', 'created_at'
    )
    list_filter = ('payment_method', 'status', 'created_at')
    search_fields = ('payment_id', 'user__username')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)

    fieldsets = (
        ("Payment Details", {
            'fields': ('user', 'payment_id', 'payment_method', 'amount_paid', 'status')
        }),
        ("System Info", {
            'fields': ('created_at',)
        }),
    )
