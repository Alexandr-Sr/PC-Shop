from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import (
    urlsafe_base64_encode,
    urlsafe_base64_decode,
    url_has_allowed_host_and_scheme,
)
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.db.models import Q, F
from django.views.decorators.http import require_POST, require_http_methods
from django.views.decorators.vary import vary_on_headers
from django.core.paginator import Paginator
from .models import Product, Category, Order, OrderItem, Profile
from .forms import RegisterForm, ProfileForm, CheckoutForm, ServiceForm
from .notifications import send_telegram


def home(request):
    return render(
        request,
        "store/home.html",
        {
            "products": Product.objects.filter(is_active=True, stock__gt=0)[:8],
            "categories": Category.objects.all(),
        },
    )


@vary_on_headers("X-Requested-With")
def catalog(request):
    # Отображение: в каталог попадают только активные товары.
    products = Product.objects.filter(is_active=True)

    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if category:
        products = products.filter(category__slug=category)

    # Сортировка: принимаем только разрешённые поля.
    sort = request.GET.get("sort", "")
    if sort in ("price", "-price", "name"):
        products = products.order_by(sort)

    # Один набор данных используется для полной страницы и AJAX-ответа.
    context = {
        "page": Paginator(products, 12).get_page(request.GET.get("page")),
        "categories": Category.objects.all(),
        "q": q,
        "selected_category": category,
        "sort": sort,
    }

    # fetch() запрашивает только карточки и пагинацию, без шапки и формы.
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return render(request, "store/_catalog_results.html", context)

    return render(request, "store/catalog.html", context)


def product_detail(request, slug):
    return render(
        request,
        "store/product.html",
        {"product": get_object_or_404(Product, slug=slug, is_active=True)},
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        url = f"{settings.SITE_URL}/verify/{uid}/{token}/"
        send_mail(
            "PC Shop: подтвердите email",
            f"Здравствуйте! Подтвердите email по ссылке:\n{url}",
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
        )
        messages.success(
            request,
            "Аккаунт создан. Откройте письмо с подтверждением. Если SMTP не настроен, ссылка находится в консоли сервера.",
        )
        return redirect("login")
    return render(
        request,
        "store/form.html",
        {"form": form, "heading": "Регистрация", "button": "Создать аккаунт"},
    )


@require_http_methods(["GET", "POST"])
def verify(request, uidb64, token):
    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (User.DoesNotExist, ValueError, TypeError, OverflowError):
        user = None
    if (
        user
        and not user.is_active
        and Profile.objects.filter(user=user, email_verified=False).exists()
        and default_token_generator.check_token(user, token)
    ):
        # GET только показывает форму. Активация — POST с CSRF-токеном.
        if request.method == "GET":
            return render(request, "store/verify.html")
        user.is_active = True
        user.save(update_fields=["is_active"])
        profile = user.profile
        profile.email_verified = True
        profile.save(update_fields=["email_verified"])
        messages.success(request, "Email подтверждён. Теперь можно войти.")
    else:
        messages.error(request, "Ссылка недействительна или уже использована.")
    return redirect("login")


@login_required
def profile(request):
    p, _ = Profile.objects.get_or_create(
        user=request.user,
        defaults={
            "full_name": request.user.username,
            "city": "Алматы",
            "phone": "+70000000000",
        },
    )
    form = ProfileForm(request.POST or None, request.FILES or None, instance=p)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Профиль обновлён")
        return redirect("profile")
    return render(
        request,
        "store/profile.html",
        {"form": form, "orders": request.user.orders.prefetch_related("items")[:20]},
    )


def get_cart(request):
    raw = request.session.get("cart", {})
    products = Product.objects.filter(pk__in=raw.keys(), is_active=True)
    items = []
    total = Decimal("0")
    for p in products:
        qty = min(max(int(raw.get(str(p.pk), 0)), 0), p.stock)
        if qty:
            subtotal = p.price * qty
            total += subtotal
            items.append({"product": p, "qty": qty, "subtotal": subtotal})
    return items, total


@require_POST
def add_cart(request, pk):
    p = get_object_or_404(Product, pk=pk, is_active=True)
    cart = request.session.get("cart", {})
    qty = max(1, min(int(request.POST.get("quantity", 1) or 1), 99))
    existing = int(cart.get(str(pk), 0))
    if p.stock > existing:
        cart[str(pk)] = min(p.stock, existing + qty)
        request.session["cart"] = cart
        messages.success(request, "Товар добавлен в корзину")
    else:
        messages.warning(request, "Недостаточно товара на складе")
    # Не перенаправляем пользователя на чужой сайт или javascript:-URL.
    next_url = request.POST.get("next", "")
    if next_url.startswith(
        ("/", "http://", "https://")
    ) and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect("cart")


@require_POST
def remove_cart(request, pk):
    cart = request.session.get("cart", {})
    cart.pop(str(pk), None)
    request.session["cart"] = cart
    return redirect("cart")


def cart(request):
    items, total = get_cart(request)
    return render(request, "store/cart.html", {"items": items, "total": total})


@login_required
def checkout(request):
    items, total = get_cart(request)
    if not items:
        messages.warning(request, "Корзина пуста")
        return redirect("catalog")
    initial = {
        "full_name": request.user.profile.full_name,
        "phone": request.user.profile.phone,
        "city": request.user.profile.city,
    }
    form = CheckoutForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            fresh = []
            new_total = Decimal("0")
            for item in items:
                p = Product.objects.select_for_update().get(pk=item["product"].pk)
                if not p.is_active or p.stock < item["qty"]:
                    messages.error(
                        request, f"Изменился остаток: {p.name}. Обновите корзину."
                    )
                    return redirect("cart")
                fresh.append((p, item["qty"]))
                new_total += p.price * item["qty"]
            order = form.save(commit=False)
            order.user = request.user
            order.total = new_total
            order.save()
            for p, qty in fresh:
                OrderItem.objects.create(
                    order=order,
                    product=p,
                    product_name=p.name,
                    price=p.price,
                    quantity=qty,
                )
                Product.objects.filter(pk=p.pk).update(stock=F("stock") - qty)
            request.session["cart"] = {}
            transaction.on_commit(
                lambda: send_telegram(
                    "🖥 PC Shop — новый заказ #{}\nПокупатель: {}\nТелефон: {}\nГород: {}\nПолучение: {}\nТовары:\n{}\nСумма: {:,.0f} ₸\nСтатус: Новый".format(
                        order.pk,
                        order.full_name,
                        order.phone,
                        order.city,
                        order.get_delivery_method_display(),
                        "\n".join(f"• {p.name} × {qty}" for p, qty in fresh),
                        order.total,
                    )
                )
            )
        return redirect("order_success", pk=order.pk)
    return render(
        request, "store/checkout.html", {"form": form, "items": items, "total": total}
    )


@login_required
def order_success(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    return render(request, "store/success.html", {"order": order})


def services(request):
    form = ServiceForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        send_telegram(
            f"🔧 Заявка на услугу #{obj.pk}\n{obj.get_service_display()}\n{obj.name}\n{obj.phone}\n{obj.details}"
        )
        messages.success(request, "Заявка принята! Мы свяжемся с вами.")
        return redirect("services")
    return render(request, "store/services.html", {"form": form})
