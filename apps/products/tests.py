import io
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Category, Product


class CatalogTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin@example.com", "x", full_name="Admin")
        self.customer = User.objects.create_user("c@example.com", "x", full_name="Customer")
        self.category = Category.objects.create(name="Clothing")
        self.product = Product.objects.create(category=self.category, name="Shirt", price=500, stock=5)

    def test_anyone_reads_but_only_admin_writes(self):
        url = reverse("category-list")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(reverse("product-list")).status_code, 200)
        self.assertEqual(self.client.post(url, {"name": "Shoes"}).status_code, 401)
        self.client.force_authenticate(self.customer)
        self.assertEqual(self.client.post(url, {"name": "Shoes"}).status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(url, {"name": "Shoes"}).status_code, 201)

    def test_product_crud(self):
        self.client.force_authenticate(self.admin)
        data = {"name": "Cap", "price": "200", "stock": 3, "category": self.category.pk}
        created = self.client.post(reverse("product-list"), data)
        self.assertEqual(created.status_code, 201)
        url = reverse("product-detail", args=[created.data["id"]])
        self.assertEqual(self.client.patch(url, {"price": "250"}).data["price"], "250.00")
        self.assertEqual(self.client.patch(url, {"price": "-1"}).status_code, 400)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_category_with_products_cannot_be_deleted(self):
        self.client.force_authenticate(self.admin)
        url = reverse("category-detail", args=[self.category.pk])
        self.assertEqual(self.client.delete(url).status_code, 409)

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_image_upload_and_delete(self):
        url = reverse("product-upload-image", args=[self.product.pk])
        buffer = io.BytesIO()
        Image.new("RGB", (10, 10)).save(buffer, "PNG")

        def file(content):
            return {"image": SimpleUploadedFile("a.png", content, "image/png")}

        self.client.force_authenticate(self.customer)
        self.assertEqual(self.client.post(url, file(buffer.getvalue()), format="multipart").status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(url, file(b"not an image"), format="multipart").status_code, 400)
        response = self.client.post(url, file(buffer.getvalue()), format="multipart")
        self.assertEqual(response.status_code, 201)
        delete_url = reverse("product-delete-image", args=[self.product.pk, response.data["id"]])
        self.assertEqual(self.client.delete(delete_url).status_code, 204)
