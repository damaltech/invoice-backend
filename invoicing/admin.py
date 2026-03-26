from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import (
    Customer,
    Invoice,
    InvoiceItem,
    Payment,
    PrintFormat,
    Product,
    Quotation,
    QuotationItem,
    User,
)


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ["email"]
    list_display = ["email", "name", "role", "is_staff", "is_superuser"]
    search_fields = ["email", "name"]
    filter_horizontal = ["groups", "user_permissions"]

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal", {"fields": ("name", "role")}),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "name", "role", "password1", "password2"),
            },
        ),
    )


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "phone", "email", "address"]
    search_fields = ["name", "email", "phone"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "price", "tax_percent"]


class QuotationItemInline(admin.TabularInline):
    model = QuotationItem
    extra = 0
    fields = ["product", "plan_label", "line_description", "quantity", "unit_price", "tax_rate", "line_total"]
    readonly_fields = ["line_total"]


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ["id", "quotation_number", "customer", "date", "status", "total_amount"]
    list_filter = ["status"]
    search_fields = ["quotation_number", "customer__name"]
    inlines = [QuotationItemInline]
    fieldsets = (
        (None, {"fields": ("quotation_number", "customer", "date", "status", "total_amount")}),
        ("Print / template", {"fields": ("logo", "note", "issuer_address", "issuer_phone", "issuer_email")}),
    )


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 0
    fields = ["product", "plan_label", "line_description", "quantity", "unit_price", "tax_rate", "line_total"]
    readonly_fields = ["line_total"]


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0


@admin.register(PrintFormat)
class PrintFormatAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "document_type", "is_default", "updated_at"]
    list_filter = ["document_type", "is_default"]
    search_fields = ["name"]


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ["id", "invoice_number", "customer", "quotation", "date", "status", "total_amount"]
    list_filter = ["status"]
    search_fields = ["invoice_number", "customer__name"]
    inlines = [InvoiceItemInline, PaymentInline]
