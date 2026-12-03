from decimal import Decimal
from django.core.management.base import BaseCommand
from store.models import Category, Product

DATA = {
    "Видеокарты": [
        (
            "GeForce RTX 4070 SUPER",
            "rtx-4070-super",
            329990,
            8,
            "Мощная видеокарта для игр в 1440p.",
        ),
        (
            "Radeon RX 7800 XT",
            "radeon-rx-7800-xt",
            289990,
            6,
            "16 ГБ видеопамяти и высокая производительность.",
        ),
    ],
    "Процессоры": [
        (
            "AMD Ryzen 7 7800X3D",
            "ryzen-7-7800x3d",
            209990,
            10,
            "Игровой процессор с 3D V-Cache.",
        ),
        (
            "Intel Core i5-14600K",
            "core-i5-14600k",
            154990,
            12,
            "Процессор для игр и работы.",
        ),
    ],
    "Ноутбуки": [
        (
            "ASUS TUF Gaming A15",
            "asus-tuf-a15",
            589990,
            5,
            "Игровой ноутбук с быстрым экраном.",
        ),
        (
            "Lenovo Legion 5",
            "lenovo-legion-5",
            699990,
            4,
            "Игровой ноутбук с эффективным охлаждением.",
        ),
    ],
    "Периферия": [
        (
            "HyperX Alloy Origins",
            "hyperx-alloy-origins",
            54990,
            22,
            "Механическая клавиатура с RGB-подсветкой.",
        ),
        (
            "Logitech G Pro X Superlight",
            "logitech-g-pro-x",
            62990,
            18,
            "Лёгкая беспроводная игровая мышь.",
        ),
    ],
    "Комплектующие": [
        (
            "Samsung 990 PRO 1TB",
            "samsung-990-pro-1tb",
            69990,
            15,
            "Быстрый SSD накопитель NVMe.",
        ),
        (
            "Kingston Fury Beast 32GB",
            "kingston-fury-32gb",
            44990,
            20,
            "Комплект оперативной памяти 32 ГБ.",
        ),
    ],
}


class Command(BaseCommand):
    help = "Заполняет каталог демонстрационными товарами (без изображений, используются CSS-заглушки)"

    def handle(self, *args, **kwargs):
        for name, items in DATA.items():
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={
                    "slug": {
                        "Видеокарты": "gpu",
                        "Процессоры": "cpu",
                        "Ноутбуки": "laptops",
                        "Периферия": "peripherals",
                        "Комплектующие": "components",
                    }[name]
                },
            )
            for title, slug, price, stock, description in items:
                Product.objects.get_or_create(
                    slug=slug,
                    defaults={
                        "category": cat,
                        "name": title,
                        "price": Decimal(price),
                        "stock": stock,
                        "description": description,
                    },
                )
        self.stdout.write(self.style.SUCCESS("Готово: 10 демонстрационных товаров."))
