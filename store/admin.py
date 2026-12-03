from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
from .models import Category, Product, Profile, Order, OrderItem, ServiceRequest


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "price", "stock", "is_active"]
    list_filter = ["category", "is_active"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ("name",)}


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["product", "product_name", "price", "quantity"]
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "full_name",
        "city",
        "total",
        "status",
        "is_confirmed",
        "created_at",
    ]
    list_filter = ["status", "is_confirmed", "delivery_method"]
    search_fields = ["full_name", "phone"]
    list_editable = ["status", "is_confirmed"]
    inlines = [OrderItemInline]
    readonly_fields = [
        "user",
        "full_name",
        "phone",
        "city",
        "address",
        "delivery_method",
        "comment",
        "total",
        "created_at",
    ]


@admin.register(ServiceRequest)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ["name", "phone", "service", "is_processed", "created_at"]
    list_editable = ["is_processed"]


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    extra = 0


class CustomUserAdmin(UserAdmin):
    inlines = [ProfileInline]
    list_display = UserAdmin.list_display + ("is_active",)


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)
