from django.contrib import admin, messages
from rest_framework.exceptions import ValidationError

from .models import Order, OrderItem
from .services import change_status


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ["product", "product_name", "price", "quantity"]

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "status", "total_price", "created_at"]
    list_filter = ["status"]
    search_fields = ["user__email", "phone"]
    inlines = [OrderItemInline]
    # Status is changed with the actions below, so the stock rules always run.
    readonly_fields = ["user", "status", "total_price"]
    actions = ["confirm", "ship", "deliver", "cancel"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def _change(self, request, queryset, new_status):
        for order in queryset:
            try:
                change_status(order.pk, new_status)
            except ValidationError as error:
                self.message_user(request, f"{order}: {error.detail['status']}", messages.ERROR)

    @admin.action(description="Mark as confirmed")
    def confirm(self, request, queryset):
        self._change(request, queryset, "confirmed")

    @admin.action(description="Mark as shipped")
    def ship(self, request, queryset):
        self._change(request, queryset, "shipped")

    @admin.action(description="Mark as delivered")
    def deliver(self, request, queryset):
        self._change(request, queryset, "delivered")

    @admin.action(description="Cancel and restore stock")
    def cancel(self, request, queryset):
        self._change(request, queryset, "cancelled")
