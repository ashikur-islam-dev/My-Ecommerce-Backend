from rest_framework import serializers

from .models import Category, Product, ProductImage


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "description"]


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image"]


class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Product
        fields = ["id", "name", "description", "price", "stock", "category", "category_name", "images"]

    def update(self, product, validated_data):
        # Save only the fields that were sent, so editing a price cannot
        # overwrite stock that an order reduced a moment ago.
        for field, value in validated_data.items():
            setattr(product, field, value)
        product.save(update_fields=[*validated_data, "updated_at"])
        return product
