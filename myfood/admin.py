
from django.contrib import admin
from .models import Coffee, Order, OrderItem


@admin.register(Coffee)
class CoffeeAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'category', 'price', 'quantity')
    list_filter = ('category',)
    search_fields = ('name',)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product_name', 'quantity', 'price')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'customer_name',
        'user',
        'total_amount',
        'payment_method',
        'status',
        'order_date'
    )

    list_filter = ('status', 'payment_method', 'order_date')
    search_fields = ('customer_name', 'phone', 'user__username')
    list_editable = ('status',)
    readonly_fields = ('order_date',)
    inlines = [OrderItemInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'product_name', 'quantity', 'price')
