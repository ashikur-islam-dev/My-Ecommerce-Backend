import os
import tempfile
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from apps.accounts.models import User

from .models import Category, Product, ProductImage


class SeedDemoDataTests(TestCase):
    def test_seed_is_idempotent_and_does_not_change_accounts(self):
        user = User.objects.create_user(
            "existing@example.com",
            "test-password",
            full_name="Existing Customer",
        )
        original_user_state = (user.password, user.is_staff, user.is_superuser)

        call_command("seed_demo_data")
        call_command("seed_demo_data")

        self.assertEqual(
            set(Category.objects.values_list("name", flat=True)),
            {"Men", "Women", "Kids"},
        )
        self.assertEqual(Product.objects.count(), 8)
        user.refresh_from_db()
        self.assertEqual(
            (user.password, user.is_staff, user.is_superuser),
            original_user_state,
        )

    def test_render_startup_seed_requires_explicit_environment_flag(self):
        with patch.dict(os.environ, {"SEED_DEMO_DATA_ON_START": "false"}):
            call_command("seed_demo_data", if_enabled=True)
        self.assertEqual(Product.objects.count(), 0)

        with patch.dict(os.environ, {"SEED_DEMO_DATA_ON_START": "true"}):
            call_command("seed_demo_data", if_enabled=True)
        self.assertEqual(Product.objects.count(), 8)

    def test_optional_images_are_valid_and_not_duplicated(self):
        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                call_command("seed_demo_data", with_images=True)
                self.assertEqual(ProductImage.objects.count(), 8)

                for product_image in ProductImage.objects.all():
                    self.assertLessEqual(product_image.image.size, 2 * 1024 * 1024)
                    with product_image.image.open("rb") as image_file:
                        with Image.open(image_file) as image:
                            self.assertEqual(image.format, "PNG")
                            image.verify()

                call_command("seed_demo_data", with_images=True)
                self.assertEqual(ProductImage.objects.count(), 8)
