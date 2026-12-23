from django.urls import reverse
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.cart.models import Cart
from apps.products.models import Category, Product

from .models import Order

SHIPPING = {"phone": "01712345678", "address": "Saheb Bazar, Rajshahi"}


class OrderTests(APITestCase):
    def setUp(self):
        category = Category.objects.create(name="Clothing")
        self.product = Product.objects.create(category=category, name="Shirt", price=500, stock=5)
        self.customer = User.objects.create_user("c@example.com", "x", full_name="C")
        self.admin = User.objects.create_superuser("a@example.com", "x", full_name="A")
        self.client.force_authenticate(self.customer)

    def place_order(self, quantity=2):
        cart, _ = Cart.objects.get_or_create(user=self.customer)
        cart.items.create(product=self.product, quantity=quantity)
        return self.client.post(reverse("order-list"), {**SHIPPING, "total_price": "1"})

    def stock(self):
        self.product.refresh_from_db()
        return self.product.stock

    def test_order_uses_database_price_reduces_stock_and_empties_cart(self):
        response = self.place_order()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["total_price"], "1000.00")
        self.assertEqual(self.stock(), 3)
        self.assertEqual(self.client.get(reverse("cart")).data["items"], [])

    def test_empty_cart_or_not_enough_stock_saves_nothing(self):
        self.assertEqual(self.client.post(reverse("order-list"), SHIPPING).status_code, 400)
        self.assertEqual(self.place_order(quantity=6).status_code, 400)
        self.assertFalse(Order.objects.exists())
        self.assertEqual(self.stock(), 5)

    def test_cancel_returns_stock_only_once(self):
        url = reverse("order-cancel", args=[self.place_order().data["id"]])
        self.assertEqual(self.client.post(url).data["status"], "cancelled")
        self.assertEqual(self.client.post(url).status_code, 400)
        self.assertEqual(self.stock(), 5)

    def test_only_admin_changes_status_in_the_right_order(self):
        order_id = self.place_order().data["id"]
        url = reverse("order-set-status", args=[order_id])
        self.assertEqual(self.client.patch(url, {"status": "confirmed"}).status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.patch(url, {"status": "delivered"}).status_code, 400)
        self.assertEqual(self.client.patch(url, {"status": "confirmed"}).status_code, 200)
        self.client.force_authenticate(self.customer)
        self.assertEqual(self.client.post(reverse("order-cancel", args=[order_id])).status_code, 400)

    def test_customers_cannot_see_each_others_orders(self):
        url = reverse("order-detail", args=[self.place_order().data["id"]])
        self.client.force_authenticate(User.objects.create_user("o@example.com", "x", full_name="O"))
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_order_history_survives_product_deletion(self):
        order_id = self.place_order().data["id"]
        self.product.delete()
        item = self.client.get(reverse("order-detail", args=[order_id])).data["items"][0]
        self.assertEqual((item["product"], item["product_name"]), (None, "Shirt"))

    def test_django_admin_cancel_action_returns_stock(self):
        order_id = self.place_order().data["id"]
        self.client.force_login(self.admin)
        self.client.post(reverse("admin:orders_order_changelist"), {"action": "cancel", "_selected_action": [order_id]})
        self.assertEqual(self.stock(), 5)
