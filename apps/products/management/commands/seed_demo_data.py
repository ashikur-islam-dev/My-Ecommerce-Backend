import os
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management import BaseCommand, CommandError
from django.db import DEFAULT_DB_ALIAS, connections, transaction
from django.utils.text import slugify
from PIL import Image, ImageDraw, ImageFont

from apps.products.models import Category, Product, ProductImage


CATEGORIES = [
    ("Men", "Everyday menswear, from relaxed basics to smart-casual layers."),
    ("Women", "Versatile wardrobe staples and comfortable everyday styles."),
    ("Kids", "Comfortable, durable clothing for active kids."),
]

PRODUCTS = [
    {
        "category": "Men",
        "name": "Everyday Cotton Crew T-Shirt",
        "description": "A soft midweight cotton jersey tee with a classic crew neck and an easy regular fit.",
        "price": "18.50",
        "stock": 24,
        "image_kind": "top",
        "image_color": "#5B7891",
    },
    {
        "category": "Men",
        "name": "Oxford Button-Down Shirt",
        "description": "A breathable cotton Oxford shirt with a button-down collar for work or weekends.",
        "price": "42.00",
        "stock": 16,
        "image_kind": "shirt",
        "image_color": "#A7B9C9",
    },
    {
        "category": "Men",
        "name": "Lightweight Zip Hoodie",
        "description": "A brushed-cotton zip hoodie with a soft lining, ribbed cuffs, and front pockets.",
        "price": "59.00",
        "stock": 12,
        "image_kind": "hoodie",
        "image_color": "#68745E",
    },
    {
        "category": "Women",
        "name": "Linen Blend Relaxed Blouse",
        "description": "A lightweight linen-blend blouse with a relaxed drape and simple button front.",
        "price": "36.00",
        "stock": 18,
        "image_kind": "top",
        "image_color": "#C7866D",
    },
    {
        "category": "Women",
        "name": "High-Rise Straight-Leg Jeans",
        "description": "Classic five-pocket denim with a comfortable high rise and straight-leg cut.",
        "price": "64.00",
        "stock": 14,
        "image_kind": "trousers",
        "image_color": "#526D8A",
    },
    {
        "category": "Women",
        "name": "Everyday Knit Midi Dress",
        "description": "A soft stretch-knit midi dress with short sleeves and an easy, flattering shape.",
        "price": "48.00",
        "stock": 10,
        "image_kind": "dress",
        "image_color": "#9B6F79",
    },
    {
        "category": "Kids",
        "name": "Kids Cotton Graphic T-Shirt",
        "description": "A colorfast cotton tee with a comfortable fit for school, play, and weekends.",
        "price": "14.50",
        "stock": 28,
        "image_kind": "top",
        "image_color": "#D49B48",
    },
    {
        "category": "Kids",
        "name": "Kids Fleece Zip Hoodie",
        "description": "A cozy fleece hoodie with a full-length zip and roomy front pockets.",
        "price": "29.00",
        "stock": 15,
        "image_kind": "hoodie",
        "image_color": "#6F91A0",
    },
]

MAX_IMAGE_SIZE = 2 * 1024 * 1024


def build_sample_image(name, kind, color):
    image = Image.new("RGB", (640, 640), "#F5F2EC")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (34, 34, 606, 606),
        radius=34,
        fill="#FFFFFF",
        outline="#E3DED5",
        width=2,
    )
    draw.ellipse((106, 72, 534, 500), fill="#F0ECE4")
    outline = "#334047"

    if kind == "trousers":
        draw.polygon(
            [(205, 164), (435, 164), (420, 260), (399, 472), (323, 472),
             (310, 300), (296, 472), (218, 472), (203, 260)],
            fill=color,
            outline=outline,
        )
        draw.line((205, 224, 435, 224), fill=outline, width=5)
        draw.line((320, 225, 320, 285), fill=outline, width=4)
    elif kind == "dress":
        draw.polygon(
            [(258, 145), (382, 145), (410, 246), (500, 462),
             (140, 462), (230, 246)],
            fill=color,
            outline=outline,
        )
        draw.line((255, 252, 385, 252), fill=outline, width=4)
    else:
        draw.polygon(
            [(245, 150), (285, 130), (320, 174), (355, 130), (395, 150),
             (475, 230), (426, 276), (402, 248), (402, 458), (238, 458),
             (238, 248), (214, 276), (165, 230)],
            fill=color,
            outline=outline,
        )
        draw.arc((285, 132, 355, 205), start=0, end=180, fill=outline, width=4)
        if kind == "shirt":
            draw.line((320, 190, 320, 440), fill="#FFFFFF", width=4)
        elif kind == "hoodie":
            draw.arc((274, 128, 366, 220), start=180, end=360, fill=outline, width=5)
            draw.rounded_rectangle((280, 350, 360, 390), radius=10, outline=outline, width=4)

    draw.text((58, 535), name[:48], fill="#30383B", font=ImageFont.load_default())
    draw.text((58, 565), "ORIGINAL DEMO ILLUSTRATION", fill="#737B7E", font=ImageFont.load_default())
    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    image_data = output.getvalue()
    if len(image_data) > MAX_IMAGE_SIZE:
        raise CommandError("Generated demo image exceeded the 2 MB upload limit.")
    return image_data


class Command(BaseCommand):
    help = "Create idempotent demo categories and clothing products."

    def add_arguments(self, parser):
        parser.add_argument(
            "--database",
            default=DEFAULT_DB_ALIAS,
            choices=tuple(connections),
            help='Database alias to seed. Defaults to "default".',
        )
        parser.add_argument(
            "--with-images",
            action="store_true",
            help="Generate valid PNG demo illustrations for products without images.",
        )
        parser.add_argument(
            "--if-enabled",
            action="store_true",
            help="Run only when SEED_DEMO_DATA_ON_START=true.",
        )

    def handle(self, *args, **options):
        if options["if_enabled"] and os.getenv(
            "SEED_DEMO_DATA_ON_START", ""
        ).strip().lower() != "true":
            self.stdout.write("Demo-data seeding is disabled; no changes made.")
            return

        database = options["database"]
        create_images = options["with_images"]
        category_count = 0
        product_count = 0
        image_count = 0

        with transaction.atomic(using=database):
            categories = {}
            for name, description in CATEGORIES:
                category, created = Category.objects.using(database).get_or_create(
                    name=name,
                    defaults={"description": description},
                )
                categories[name] = (
                    Category.objects.using(database)
                    .select_for_update()
                    .get(pk=category.pk)
                )
                category_count += int(created)

            for item in PRODUCTS:
                category = categories[item["category"]]
                product = (
                    Product.objects.using(database)
                    .filter(category=category, name__iexact=item["name"])
                    .first()
                )
                if product is None:
                    product = Product.objects.using(database).create(
                        category=category,
                        name=item["name"],
                        description=item["description"],
                        price=item["price"],
                        stock=item["stock"],
                    )
                    product_count += 1

                if create_images and not ProductImage.objects.using(database).filter(
                    product_id=product.pk
                ).exists():
                    product_image = ProductImage(product=product)
                    product_image.image.save(
                        f"demo-{slugify(item['name'])}.png",
                        ContentFile(
                            build_sample_image(
                                item["name"],
                                item["image_kind"],
                                item["image_color"],
                            )
                        ),
                        save=False,
                    )
                    product_image.save(using=database)
                    image_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data ready: {category_count} categories, "
                f"{product_count} products, and {image_count} images created."
            )
        )
