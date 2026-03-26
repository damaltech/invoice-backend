from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from rest_framework import serializers

from .models import (
    Customer,
    Invoice,
    InvoiceItem,
    Payment,
    PrintFormat,
    Product,
    Quotation,
    QuotationItem,
)

User = get_user_model()

_M2M_OMIT = object()
_NESTED_ITEMS_OMIT = object()


class PermissionSerializer(serializers.ModelSerializer):
    app_label = serializers.CharField(source="content_type.app_label", read_only=True)
    model = serializers.CharField(source="content_type.model", read_only=True)

    class Meta:
        model = Permission
        fields = ["id", "name", "codename", "app_label", "model"]


class GroupSerializer(serializers.ModelSerializer):
    permissions = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Permission.objects.select_related("content_type").all(),
        required=False,
    )

    class Meta:
        model = Group
        fields = ["id", "name", "permissions"]


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, style={"input_type": "password"})
    groups = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Group.objects.all(),
        required=False,
    )
    user_permissions = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Permission.objects.all(),
        required=False,
    )

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "name",
            "role",
            "created_at",
            "password",
            "groups",
            "user_permissions",
        ]
        read_only_fields = ["created_at"]

    def create(self, validated_data):
        groups = validated_data.pop("groups", None)
        user_permissions = validated_data.pop("user_permissions", None)
        password = validated_data.pop("password", None)
        user = User(**validated_data)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save()
        if groups is not None:
            user.groups.set(groups)
        if user_permissions is not None:
            user.user_permissions.set(user_permissions)
        return user

    def update(self, instance, validated_data):
        groups = validated_data.pop("groups", _M2M_OMIT)
        user_permissions = validated_data.pop("user_permissions", _M2M_OMIT)
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        if groups is not _M2M_OMIT:
            instance.groups.set(groups)
        if user_permissions is not _M2M_OMIT:
            instance.user_permissions.set(user_permissions)
        return instance


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["id", "name", "phone", "email", "address"]


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "name", "description", "price", "tax_percent"]


class QuotationItemSerializer(serializers.ModelSerializer):
    line_total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    plan_display = serializers.SerializerMethodField()
    description_display = serializers.SerializerMethodField()

    class Meta:
        model = QuotationItem
        fields = [
            "id",
            "quotation",
            "product",
            "product_name",
            "plan_label",
            "line_description",
            "plan_display",
            "description_display",
            "quantity",
            "unit_price",
            "tax_rate",
            "line_total",
        ]
        extra_kwargs = {
            "quotation": {"required": False},
            "unit_price": {"required": False},
            "tax_rate": {"required": False},
        }

    def get_plan_display(self, obj):
        label = (obj.plan_label or "").strip()
        return label if label else obj.product.name

    def get_description_display(self, obj):
        text = (obj.line_description or "").strip()
        return text if text else (obj.product.description or "")

    def create(self, validated_data):
        product = validated_data["product"]
        if validated_data.get("unit_price") is None:
            validated_data["unit_price"] = product.price
        if validated_data.get("tax_rate") is None:
            validated_data["tax_rate"] = product.tax_percent
        return super().create(validated_data)


class QuotationListSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    logo = serializers.ImageField(read_only=True, use_url=True, allow_null=True)

    class Meta:
        model = Quotation
        fields = [
            "id",
            "quotation_number",
            "customer",
            "customer_name",
            "date",
            "status",
            "total_amount",
            "note",
            "issuer_address",
            "issuer_phone",
            "issuer_email",
            "logo",
        ]


class QuotationSerializer(serializers.ModelSerializer):
    items = QuotationItemSerializer(many=True, required=False)
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    logo = serializers.ImageField(required=False, allow_null=True, use_url=True)

    class Meta:
        model = Quotation
        fields = [
            "id",
            "quotation_number",
            "customer",
            "customer_name",
            "date",
            "status",
            "total_amount",
            "note",
            "issuer_address",
            "issuer_phone",
            "issuer_email",
            "logo",
            "items",
        ]
        read_only_fields = ["total_amount"]

    @staticmethod
    def _create_quotation_items(quotation, items_data):
        for row in items_data:
            product = row["product"]
            unit_price = row.get("unit_price")
            if unit_price is None:
                unit_price = product.price
            tax_rate = row.get("tax_rate")
            if tax_rate is None:
                tax_rate = product.tax_percent
            QuotationItem.objects.create(
                quotation=quotation,
                product=product,
                plan_label=row.get("plan_label") or "",
                line_description=row.get("line_description") or "",
                quantity=row["quantity"],
                unit_price=unit_price,
                tax_rate=tax_rate,
            )

    def create(self, validated_data):
        items_data = validated_data.pop("items", [])
        quotation = Quotation.objects.create(**validated_data)
        self._create_quotation_items(quotation, items_data)
        return quotation

    def update(self, instance, validated_data):
        items_data = validated_data.pop("items", _NESTED_ITEMS_OMIT)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if items_data is not _NESTED_ITEMS_OMIT:
            instance.items.all().delete()
            self._create_quotation_items(instance, items_data)
        return instance


class InvoiceItemSerializer(serializers.ModelSerializer):
    line_total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    plan_display = serializers.SerializerMethodField()
    description_display = serializers.SerializerMethodField()

    class Meta:
        model = InvoiceItem
        fields = [
            "id",
            "invoice",
            "product",
            "product_name",
            "plan_label",
            "line_description",
            "plan_display",
            "description_display",
            "quantity",
            "unit_price",
            "tax_rate",
            "line_total",
        ]
        extra_kwargs = {
            "invoice": {"required": False},
            "unit_price": {"required": False},
            "tax_rate": {"required": False},
        }

    def get_plan_display(self, obj):
        label = (obj.plan_label or "").strip()
        return label if label else obj.product.name

    def get_description_display(self, obj):
        text = (obj.line_description or "").strip()
        return text if text else (obj.product.description or "")

    def create(self, validated_data):
        product = validated_data["product"]
        if validated_data.get("unit_price") is None:
            validated_data["unit_price"] = product.price
        if validated_data.get("tax_rate") is None:
            validated_data["tax_rate"] = product.tax_percent
        return super().create(validated_data)


class InvoiceListSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    quotation_number = serializers.CharField(
        source="quotation.quotation_number",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Invoice
        fields = [
            "id",
            "invoice_number",
            "customer",
            "customer_name",
            "quotation",
            "quotation_number",
            "date",
            "status",
            "total_amount",
        ]


class InvoiceSerializer(serializers.ModelSerializer):
    items = InvoiceItemSerializer(many=True, required=False)
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    quotation_number = serializers.CharField(
        source="quotation.quotation_number",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Invoice
        fields = [
            "id",
            "invoice_number",
            "customer",
            "customer_name",
            "quotation",
            "quotation_number",
            "date",
            "status",
            "total_amount",
            "items",
        ]
        read_only_fields = ["total_amount"]

    @staticmethod
    def _create_invoice_items(invoice, items_data):
        for row in items_data:
            product = row["product"]
            unit_price = row.get("unit_price")
            if unit_price is None:
                unit_price = product.price
            tax_rate = row.get("tax_rate")
            if tax_rate is None:
                tax_rate = product.tax_percent
            InvoiceItem.objects.create(
                invoice=invoice,
                product=product,
                plan_label=row.get("plan_label") or "",
                line_description=row.get("line_description") or "",
                quantity=row["quantity"],
                unit_price=unit_price,
                tax_rate=tax_rate,
            )

    def create(self, validated_data):
        items_data = validated_data.pop("items", [])
        invoice = Invoice.objects.create(**validated_data)
        self._create_invoice_items(invoice, items_data)
        return invoice

    def update(self, instance, validated_data):
        items_data = validated_data.pop("items", _NESTED_ITEMS_OMIT)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if items_data is not _NESTED_ITEMS_OMIT:
            instance.items.all().delete()
            self._create_invoice_items(instance, items_data)
        return instance


class ConvertQuotationToInvoiceSerializer(serializers.Serializer):
    invoice_number = serializers.CharField(max_length=64)
    date = serializers.DateField()


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id",
            "invoice",
            "amount",
            "payment_date",
            "payment_method",
            "reference",
        ]


class PrintFormatSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrintFormat
        fields = [
            "id",
            "name",
            "document_type",
            "is_default",
            "html",
            "css",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]
