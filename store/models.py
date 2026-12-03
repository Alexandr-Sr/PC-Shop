from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator, MinValueValidator
from django.utils.text import slugify

CITIES = [
    "Алматы",
    "Астана",
    "Шымкент",
    "Караганда",
    "Актобе",
    "Атырау",
    "Актау",
    "Костанай",
    "Павлодар",
    "Семей",
    "Усть-Каменогорск",
    "Тараз",
    "Кызылорда",
    "Талдыкорган",
    "Туркестан",
    "Уральск",
    "Петропавловск",
    "Кокшетау",
    "Экибастуз",
    "Жезказган",
]
CITY_CHOICES = [(c, c) for c in CITIES]
phone_validator = RegexValidator(
    r"^\+7\d{10}$", "Номер должен быть в формате +7XXXXXXXXXX"
)


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    full_name = models.CharField(max_length=180)
    city = models.CharField(max_length=60, choices=CITY_CHOICES)
    phone = models.CharField(max_length=12, validators=[phone_validator])
    avatar = models.ImageField(upload_to="avatars/", blank=True)
    email_verified = models.BooleanField(default=False)

    def __str__(self):
        return self.full_name


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Категории"


class Product(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products"
    )
    name = models.CharField(max_length=180)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    price = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="products/", blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["-created_at"]


class Order(models.Model):
    STATUS = [
        ("new", "Новый"),
        ("processing", "В обработке"),
        ("done", "Выполнен"),
        ("cancelled", "Отменён"),
    ]
    DELIVERY = [("delivery", "Доставка"), ("pickup", "Самовывоз")]
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="orders")
    full_name = models.CharField(max_length=180)
    phone = models.CharField(max_length=12, validators=[phone_validator])
    city = models.CharField(max_length=60, choices=CITY_CHOICES)
    address = models.CharField(max_length=255, blank=True)
    delivery_method = models.CharField(max_length=12, choices=DELIVERY)
    comment = models.TextField(blank=True)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=12, choices=STATUS, default="new")
    is_confirmed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Заказ #{self.pk}"

    class Meta:
        ordering = ["-created_at"]


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    product_name = models.CharField(max_length=180)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField()

    @property
    def subtotal(self):
        return self.price * self.quantity


class ServiceRequest(models.Model):
    SERVICE = [("build", "Сборка ПК"), ("diagnostics", "Диагностика")]
    name = models.CharField(max_length=180)
    phone = models.CharField(max_length=12, validators=[phone_validator])
    service = models.CharField(max_length=20, choices=SERVICE)
    details = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_processed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.get_service_display()} — {self.name}"
