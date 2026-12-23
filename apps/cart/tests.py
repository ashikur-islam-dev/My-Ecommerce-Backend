from django.urls import reverse
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.products.models import Category, Product


class CartTests(APITestCase):
    def setUp(self):
        category = Category.objects.create(name="Clothing")
        self.product = Product.objects.create(category=category, name="Shirt", price=500, stock=3)
        self.user = User.objects.create_user("c@example.com", "x", full_name="C")
        self.client.force_authenticate(self.user)

    def add(self, quantity):
        return self.client.post(reverse("cart-item-list"), {"product": self.product.pk, "quantity": quantity})

    def test_add_update_and_remove(self):
        self.add(1)
        item = self.add(1).data
        self.assertEqual(item["quantity"], 2)
        self.assertEqual(self.client.get(reverse("cart")).data["total_price"], "1000.00")
        self.assertEqual(self.add(2).status_code, 400)  # more than stock
        url = reverse("cart-item-detail", args=[item["id"]])
        self.assertEqual(self.client.patch(url, {"quantity": 3}).data["quantity"], 3)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(reverse("cart")).data["items"], [])

    def test_cannot_touch_another_users_item(self):
        url = reverse("cart-item-detail", args=[self.add(1).data["id"]])
        self.client.force_authenticate(User.objects.create_user("o@example.com", "x", full_name="O"))
        self.assertEqual(self.client.delete(url).status_code, 404)
