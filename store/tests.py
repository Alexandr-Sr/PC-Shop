"""Проверки XSS, CSRF и SQL-инъекций на изолированной тестовой базе."""

import re

from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.test import Client, TestCase
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.html import escape
from django.utils.http import urlsafe_base64_encode

from .models import Category, Product, Profile, ServiceRequest


class SecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Видеокарты", slug="gpu")
        cls.product = Product.objects.create(
            category=cls.category,
            name="GeForce",
            slug="geforce",
            description="Для игр",
            price=100,
            stock=10,
        )
        cls.user = User.objects.create_user(
            username="student",
            password="test-password-123",
            is_active=False,
            email="student@example.test",
        )
        Profile.objects.create(
            user=cls.user, full_name="Student", city="Алматы", phone="+77001234567"
        )

    def setUp(self):
        # Обычный тестовый Client пропускает CSRF — здесь проверки включены.
        self.browser = Client(enforce_csrf_checks=True)

    def csrf_token(self, path="/services/", **headers):
        response = self.browser.get(path, **headers)
        self.assertEqual(response.status_code, 200)
        return re.search(
            r'name="csrfmiddlewaretoken" value="([^"]+)"', response.content.decode()
        ).group(1)

    def verification_url(self):
        return reverse(
            "verify",
            args=[
                urlsafe_base64_encode(force_bytes(self.user.pk)),
                default_token_generator.make_token(self.user),
            ],
        )

    def test_reflected_xss_is_escaped_in_search(self):
        payload = '"><img src=x onerror=alert("XSS")>'
        response = self.browser.get("/catalog/", {"q": payload})
        self.assertContains(response, escape(payload))
        self.assertNotContains(response, payload)

    def test_stored_xss_is_escaped_in_full_page_and_ajax(self):
        payload = '<img src=x onerror=alert("XSS")>'
        self.product.name = payload
        self.product.save()
        self.category.name = payload
        self.category.save()
        for headers in ({}, {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}):
            with self.subTest(headers=headers):
                response = self.browser.get("/catalog/", **headers)
                self.assertContains(response, escape(payload))
                self.assertNotContains(response, payload)

    def test_description_xss_is_escaped(self):
        payload = '<script>alert("XSS")</script>'
        self.product.description = payload
        self.product.save()
        response = self.browser.get("/product/geforce/")
        self.assertContains(response, escape(payload))
        self.assertNotContains(response, payload)

    def test_security_headers_on_pages_and_ajax(self):
        for path, headers in [
            ("/", {}),
            ("/login/", {}),
            ("/catalog/", {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}),
        ]:
            with self.subTest(path=path):
                response = self.browser.get(path, **headers)
                policy = response.headers["Content-Security-Policy"]
                self.assertIn("script-src 'self';", policy)
                self.assertNotIn("script-src 'self' 'unsafe-inline'", policy)
                self.assertIn("object-src 'none'", policy)
                self.assertIn("base-uri 'none'", policy)
                self.assertIn("form-action 'self'", policy)
                self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
                self.assertEqual(response.headers["X-Frame-Options"], "DENY")

    def test_missing_csrf_is_rejected_on_all_write_forms(self):
        paths = [
            "/login/",
            "/logout/",
            "/register/",
            "/profile/",
            "/checkout/",
            "/services/",
            f"/cart/add/{self.product.pk}/",
            f"/cart/remove/{self.product.pk}/",
            self.verification_url(),
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(self.browser.post(path, {}).status_code, 403)
        self.assertEqual(ServiceRequest.objects.count(), 0)
        self.assertNotIn("cart", self.browser.session)

    def test_incorrect_csrf_is_rejected(self):
        self.csrf_token()
        response = self.browser.post("/services/", {"csrfmiddlewaretoken": "x" * 64})
        self.assertEqual(response.status_code, 403)

    def test_foreign_origin_is_rejected_even_with_valid_token(self):
        token = self.csrf_token()
        response = self.browser.post(
            f"/cart/add/{self.product.pk}/",
            {"csrfmiddlewaretoken": token},
            HTTP_ORIGIN="https://attacker.example",
        )
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("cart", self.browser.session)

    def test_valid_csrf_accepts_service_form(self):
        token = self.csrf_token()
        response = self.browser.post(
            "/services/",
            {
                "csrfmiddlewaretoken": token,
                "name": "Student",
                "phone": "+77001234567",
                "service": "build",
                "details": "Сборка компьютера",
            },
        )
        self.assertRedirects(response, "/services/")
        self.assertEqual(ServiceRequest.objects.count(), 1)

    def test_cart_csrf_token_works_after_ajax(self):
        token = self.csrf_token("/catalog/", HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        response = self.browser.post(
            f"/cart/add/{self.product.pk}/",
            {
                "csrfmiddlewaretoken": token,
                "next": "/catalog/?q=GeForce",
            },
        )
        self.assertRedirects(response, "/catalog/?q=GeForce")
        self.assertEqual(self.browser.session["cart"], {str(self.product.pk): 1})
        self.assertTrue(self.browser.cookies["csrftoken"]["httponly"])
        self.assertEqual(self.browser.cookies["csrftoken"]["samesite"], "Lax")

    def test_cart_cannot_be_changed_with_get(self):
        for name in ("add_cart", "remove_cart"):
            with self.subTest(name=name):
                response = self.browser.get(reverse(name, args=[self.product.pk]))
                self.assertEqual(response.status_code, 405)
        self.assertNotIn("cart", self.browser.session)

    def test_verification_get_does_not_activate_account(self):
        response = self.browser.get(self.verification_url())
        self.assertContains(response, "Подтвердить email")
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)
        self.assertFalse(self.user.profile.email_verified)

    def test_verification_requires_valid_post_and_cannot_be_reused(self):
        url = self.verification_url()
        token = self.csrf_token(url)
        self.assertEqual(
            self.browser.post(url, {"csrfmiddlewaretoken": token}).status_code, 302
        )
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)
        self.assertTrue(self.user.profile.email_verified)
        # Даже после блокировки ранее использованная ссылка не активирует аккаунт.
        self.user.is_active = False
        self.user.save()
        self.browser.post(url, {"csrfmiddlewaretoken": token})
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    def test_sql_payloads_in_search_and_category_are_data(self):
        payloads = ["' OR 1=1 --", "'; DROP TABLE store_product; --"]
        for field in ("q", "category"):
            for payload in payloads:
                with self.subTest(field=field, payload=payload):
                    response = self.browser.get("/catalog/", {field: payload})
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.context["page"].paginator.count, 0)
                    self.assertEqual(Product.objects.count(), 1)
                    self.assertEqual(User.objects.count(), 1)

    def test_sql_payload_in_sort_cannot_choose_arbitrary_sql(self):
        response = self.browser.get(
            "/catalog/", {"sort": "price; DROP TABLE store_product; --"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page"].paginator.count, 1)
        self.assertEqual(Product.objects.count(), 1)

    def test_sql_payload_cannot_bypass_login(self):
        token = self.csrf_token("/login/")
        response = self.browser.post(
            "/login/",
            {
                "csrfmiddlewaretoken": token,
                "username": "' OR 1=1 --",
                "password": "wrong",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.browser.session)

    def test_unsafe_redirects_are_blocked(self):
        for target in (
            "https://attacker.example/",
            "//attacker.example/",
            "javascript:alert(1)",
            "unknown-view",
        ):
            with self.subTest(target=target):
                token = self.csrf_token()
                response = self.browser.post(
                    f"/cart/add/{self.product.pk}/",
                    {
                        "csrfmiddlewaretoken": token,
                        "next": target,
                    },
                )
                self.assertRedirects(response, "/cart/")
