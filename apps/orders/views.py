from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from . import services
from .models import Order
from .serializers import OrderSerializer, OrderStatusSerializer


class OrderViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """No update or delete: an order is a record. Only its status changes."""

    queryset = Order.objects.prefetch_related("items")
    serializer_class = OrderSerializer

    def get_queryset(self):
        orders = super().get_queryset()
        # "swagger_fake_view" is True while the API documentation is being built.
        if getattr(self, "swagger_fake_view", False) or self.request.user.is_staff:
            return orders  # admin sees all orders
        return orders.filter(user=self.request.user)  # customer sees only their own

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = services.create_order(request.user, **serializer.validated_data)
        return Response(self.get_serializer(order).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=None, responses=OrderSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        order = self.get_object()
        order = services.change_status(order.pk, "cancelled", by_customer=not request.user.is_staff)
        return Response(self.get_serializer(order).data)

    @extend_schema(request=OrderStatusSerializer, responses=OrderSerializer)
    @action(detail=True, methods=["patch"], url_path="status", permission_classes=[IsAdminUser])
    def set_status(self, request, pk=None):
        serializer = OrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = services.change_status(self.get_object().pk, serializer.validated_data["status"])
        return Response(self.get_serializer(order).data)
