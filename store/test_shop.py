from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, Order, Product, Profile


class ShopTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Видеокарты", slug="gpu")
        other_category = Category.objects.create(name="Процессоры", slug="cpu")
        products = [
            ("budget", category, 100, True),
            ("premium", category, 300, True),
            ("hidden", category, 200, False),
            ("other", other_category, 400, True),
            ("unrelated", category, 500, True),
        ]
        for slug, group, price, active in products:
            product = Product.objects.create(
                category=group,
                name=slug,
                slug=slug,
                description="gaming" if slug != "unrelated" else "office",
                price=price,
                stock=3,
                is_active=active,
            )
            if slug == "budget":
                cls.product = product
        cls.user = User.objects.create_user(username="buyer")
        Profile.objects.create(
            user=cls.user, full_name="Test Buyer", city="Алматы", phone="+77001234567"
        )

    def add_to_cart(self, quantity):
        return self.client.post(
            reverse("add_cart", args=[self.product.pk]), {"quantity": quantity}
        )

    def test_catalog_filters_active_products_and_sorts_by_price(self):
        filters = {"q": " gaming ", "category": "gpu", "sort": "-price"}
        for headers, template in (
            ({}, "store/catalog.html"),
            ({"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}, "store/_catalog_results.html"),
        ):
            with self.subTest(template=template):
                response = self.client.get(reverse("catalog"), filters, **headers)
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, template)
                self.assertEqual(
                    [product.slug for product in response.context["page"]],
                    ["premium", "budget"],
                )

    def test_cart_caps_quantity_at_stock_and_can_remove_item(self):
        self.assertRedirects(self.add_to_cart(2), reverse("cart"))
        self.assertRedirects(self.add_to_cart(2), reverse("cart"))
        response = self.client.get(reverse("cart"))
        self.assertEqual(response.context["items"][0]["qty"], 3)
        self.assertEqual(response.context["total"], Decimal("300.00"))
        response = self.client.post(reverse("remove_cart", args=[self.product.pk]))
        self.assertRedirects(response, reverse("cart"))
        self.assertEqual(self.client.session["cart"], {})

    def test_checkout_creates_order_reduces_stock_and_clears_cart(self):
        self.client.force_login(self.user)
        self.add_to_cart(2)
        response = self.client.post(
            reverse("checkout"),
            {
                "full_name": self.user.profile.full_name,
                "city": self.user.profile.city,
                "phone": self.user.profile.phone,
                "delivery_method": "pickup",
            },
        )
        order = Order.objects.get(user=self.user)
        self.assertRedirects(response, reverse("order_success", args=[order.pk]))
        self.assertEqual(order.total, Decimal("200.00"))
        item = order.items.get()
        self.assertEqual(item.product, self.product)
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.price, Decimal("100.00"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 1)
        self.assertEqual(self.client.session["cart"], {})

    def test_empty_cart_does_not_create_order(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("checkout"))
        self.assertRedirects(response, reverse("catalog"))
        self.assertFalse(Order.objects.exists())
