from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ("variant", "product_name", "size_label", "unit_price", "quantity")
    readonly_fields = fields
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("payment_ref", "user", "status", "total", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("payment_ref", "full_name", "user__username")
    readonly_fields = ("payment_ref", "created_at")
    inlines = [OrderItemInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("order", "product_name", "size_label", "quantity", "unit_price")
    search_fields = ("product_name", "order__payment_ref")
