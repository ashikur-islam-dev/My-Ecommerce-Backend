from rest_framework import serializers

from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["product", "product_name", "price", "quantity"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ["id", "user", "status", "phone", "address", "total_price", "created_at", "items"]
        # The customer sends only phone and address.
        read_only_fields = ["user", "status", "total_price"]


class OrderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["confirmed", "shipped", "delivered", "cancelled"])
