from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Cart, CartItem
from .serializers import AddItemSerializer, CartItemSerializer, CartSerializer, UpdateItemSerializer


def check_stock(product, quantity):
    if quantity > product.stock:
        raise ValidationError({"quantity": f"Only {product.stock} in stock."})


class CartView(APIView):
    @extend_schema(responses=CartSerializer)
    def get(self, request):
        items = CartItem.objects.filter(cart__user=request.user).select_related("product")
        total = sum(item.line_total for item in items)
        return Response(CartSerializer({"items": items, "total_price": total}).data)


class CartItemListView(APIView):
    @extend_schema(request=AddItemSerializer, responses={201: CartItemSerializer})
    def post(self, request):
        serializer = AddItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.validated_data["product"]

        Cart.objects.get_or_create(user=request.user)
        with transaction.atomic():
            # Lock the cart so two quick clicks are handled one after the other.
            cart = Cart.objects.select_for_update().get(user=request.user)
            item = cart.items.filter(product=product).first() or CartItem(cart=cart, product=product, quantity=0)
            item.quantity += serializer.validated_data["quantity"]
            check_stock(product, item.quantity)
            item.save()
        return Response(CartItemSerializer(item).data, status=status.HTTP_201_CREATED)


class CartItemDetailView(APIView):
    def get_item(self, pk):
        # Filtering by user means nobody can touch another person's cart.
        return get_object_or_404(CartItem, pk=pk, cart__user=self.request.user)

    @extend_schema(request=UpdateItemSerializer, responses=CartItemSerializer)
    def patch(self, request, pk):
        item = self.get_item(pk)
        serializer = UpdateItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item.quantity = serializer.validated_data["quantity"]
        check_stock(item.product, item.quantity)
        item.save()
        return Response(CartItemSerializer(item).data)

    @extend_schema(responses={204: None})
    def delete(self, request, pk):
        self.get_item(pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
