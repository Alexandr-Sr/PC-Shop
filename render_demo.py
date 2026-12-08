"""Populate the hosted demo with product photos and verified buyer accounts."""
import os

import django
from django.core.management import call_command
from django.db import transaction


def seed():
    from django.contrib.auth.models import User
    from store.models import Product, Profile

    passwords = {
        "demo-buyer-1": os.environ["DEMO_BUYER_1_PASSWORD"],
        "demo-buyer-2": os.environ["DEMO_BUYER_2_PASSWORD"],
    }
    call_command("seed_demo")

    with transaction.atomic():
        for product in Product.objects.filter(slug__in=PHOTO_SLUGS):
            image = f"demo-products/{product.slug}.webp"
            if product.image.name != image:
                product.image = image
                product.save(update_fields=["image"])

        for source_slug, suffix, title, description, price in BUNDLES:
            source = Product.objects.get(slug=source_slug)
            Product.objects.get_or_create(
                slug=f"{source_slug}-{suffix}",
                defaults={
                    "category": source.category,
                    "name": title,
                    "description": description,
                    "price": price,
                    "stock": 5,
                    "image": source.image.name,
                },
            )

        for index, (username, password) in enumerate(passwords.items(), 1):
            user, _ = User.objects.get_or_create(
                username=username, defaults={"email": f"{username}@example.com"}
            )
            if not user.check_password(password):
                user.set_password(password)
                user.save(update_fields=["password"])
            Profile.objects.get_or_create(
                user=user,
                defaults={
                    "full_name": f"Демо Покупатель {index}",
                    "city": "Алматы",
                    "phone": f"+7000000000{index}",
                    "email_verified": True,
                },
            )


PHOTO_SLUGS = (
    "asus-tuf-a15", "hyperx-alloy-origins", "logitech-g-pro-x",
    "rtx-4070-super", "lenovo-legion-5", "radeon-rx-7800-xt",
    "ryzen-7-7800x3d", "kingston-fury-32gb", "core-i5-14600k", "samsung-990-pro-1tb",
)

BUNDLES = (
    ("samsung-990-pro-1tb", "duo", "Samsung 990 PRO 1TB — комплект 2 шт.",
     "Два SSD Samsung 990 PRO по 1 ТБ. На фото показан один накопитель.", 134990),
    ("kingston-fury-32gb", "duo", "Kingston Fury Beast 32GB — комплект 2 набора",
     "Два набора памяти по 32 ГБ. На фото показан один набор.", 84990),
    ("asus-tuf-a15", "setup", "ASUS TUF Gaming A15 + мышь Logitech",
     "Ноутбук ASUS TUF Gaming A15 и мышь Logitech G Pro X Superlight. На фото показан ноутбук.", 639990),
    ("lenovo-legion-5", "setup", "Lenovo Legion 5 + клавиатура HyperX",
     "Ноутбук Lenovo Legion 5 и клавиатура HyperX Alloy Origins. На фото показан ноутбук.", 744990),
)

if __name__ == "__main__":
    django.setup()
    seed()
