from django.conf import settings
from django.db import models

from apps.products.models import Product


class Cart(models.Model):
    # OneToOne: each user has exactly one cart.
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cart")

    def __str__(self):
        return f"Cart of {self.user}"


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["id"]
        constraints = [
            # The same product appears once; adding it again raises the quantity.
            models.UniqueConstraint(fields=["cart", "product"], name="unique_product_in_cart")
        ]

    @property
    def line_total(self):
        return self.product.price * self.quantity
