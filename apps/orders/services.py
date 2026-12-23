"""Order rules. The API and Django admin both use these, so stock stays correct."""
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.cart.models import Cart
from apps.products.models import Product

from .models import Order, OrderItem

# Which status may come after which.
NEXT_STATUS = {
    "pending": ["confirmed", "cancelled"],
    "confirmed": ["shipped", "cancelled"],
    "shipped": ["delivered"],
    "delivered": [],
    "cancelled": [],
}


@transaction.atomic  # everything below succeeds together, or nothing is saved
def create_order(user, phone, address):
    # Lock the cart: a double click cannot create two orders.
    cart = Cart.objects.select_for_update().filter(user=user).first()
    items = list(cart.items.all()) if cart else []
    if not items:
        raise ValidationError({"cart": "Your cart is empty."})

    # Lock the products: two buyers cannot both take the last one.
    # in_bulk returns {id: product}.
    products = Product.objects.select_for_update().order_by("pk").in_bulk(
        [item.product_id for item in items]
    )

    order = Order.objects.create(user=user, phone=phone, address=address)
    total = 0
    for item in items:
        product = products[item.product_id]
        if item.quantity > product.stock:
            # Raising inside atomic() also removes the order created above.
            raise ValidationError({"cart": f"{product.name}: only {product.stock} in stock."})
        product.stock -= item.quantity
        product.save(update_fields=["stock"])
        OrderItem.objects.create(
            order=order,
            product=product,
            product_name=product.name,
            price=product.price,  # price from the database, never from the client
            quantity=item.quantity,
        )
        total += product.price * item.quantity

    order.total_price = total
    order.save(update_fields=["total_price"])
    cart.items.all().delete()
    return order


@transaction.atomic
def change_status(order_id, new_status, by_customer=False):
    order = Order.objects.select_for_update().get(pk=order_id)
    if by_customer and order.status != Order.Status.PENDING:
        raise ValidationError({"status": "You can only cancel a pending order."})
    if new_status not in NEXT_STATUS[order.status]:
        raise ValidationError({"status": f"Cannot change {order.status} to {new_status}."})

    if new_status == Order.Status.CANCELLED:  # give the stock back
        for item in order.items.order_by("product_id"):
            if item.product_id:
                product = Product.objects.select_for_update().get(pk=item.product_id)
                product.stock += item.quantity
                product.save(update_fields=["stock"])

    order.status = new_status
    order.save(update_fields=["status"])
    return order
