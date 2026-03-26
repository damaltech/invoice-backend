from decimal import Decimal

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import MinValueValidator
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("The email must be set")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    username = None
    email = models.EmailField("email address", unique=True)
    name = models.CharField(max_length=255)
    role = models.CharField(
        max_length=32,
        choices=[
            ("admin", "Admin"),
            ("sales", "Sales"),
            ("accountant", "Accountant"),
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    objects = UserManager()

    class Meta:
        ordering = ["email"]

    def __str__(self):
        return f"{self.name} <{self.email}>"


class Customer(models.Model):
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=64, blank=True)
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=512, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
    )
    tax_percent = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal("0"),
        help_text="Tax as a percentage added to the line (e.g. 5 for 5%).",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class QuotationStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    SENT = "sent", "Sent"
    ACCEPTED = "accepted", "Accepted"


class Quotation(models.Model):
    quotation_number = models.CharField(max_length=64, unique=True)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="quotations",
    )
    date = models.DateField()
    status = models.CharField(
        max_length=32,
        choices=QuotationStatus.choices,
        default=QuotationStatus.DRAFT,
    )
    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    note = models.TextField(
        blank=True,
        help_text="Footer note shown on the quotation (e.g. prices negotiable).",
    )
    issuer_address = models.CharField(
        max_length=512,
        blank=True,
        help_text="Company address on printed quotation (optional).",
    )
    issuer_phone = models.CharField(
        max_length=64,
        blank=True,
        help_text="Company phone on printed quotation (optional).",
    )
    issuer_email = models.EmailField(
        blank=True,
        help_text="Company email on printed quotation (optional).",
    )
    logo = models.ImageField(
        upload_to="quotation_logos/%Y/%m/",
        blank=True,
        null=True,
        help_text="Company logo image for printed / PDF quotation (PNG, JPG, SVG, etc.).",
    )

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.quotation_number


class QuotationItem(models.Model):
    quotation = models.ForeignKey(
        Quotation,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    plan_label = models.CharField(
        max_length=255,
        blank=True,
        help_text='Row label for "Plan" column (e.g. Yearly, Monthly). Falls back to product name if empty.',
    )
    line_description = models.TextField(
        blank=True,
        help_text='Longer "System description" text for the line; falls back to product description if empty.',
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    tax_rate = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal("0"),
        help_text="Snapshot of tax % for this line.",
    )
    line_total = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.quotation_id}: {self.product_id} x{self.quantity}"


class InvoiceStatus(models.TextChoices):
    UNPAID = "unpaid", "Unpaid"
    PARTIAL = "partial", "Partially paid"
    PAID = "paid", "Paid"


class Invoice(models.Model):
    invoice_number = models.CharField(max_length=64, unique=True)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="invoices",
    )
    quotation = models.ForeignKey(
        Quotation,
        on_delete=models.PROTECT,
        related_name="invoices",
        null=True,
        blank=True,
    )
    date = models.DateField()
    status = models.CharField(
        max_length=32,
        choices=InvoiceStatus.choices,
        default=InvoiceStatus.UNPAID,
    )
    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.invoice_number


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    plan_label = models.CharField(max_length=255, blank=True)
    line_description = models.TextField(blank=True)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0"))
    line_total = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.invoice_id}: {self.product_id} x{self.quantity}"


class Payment(models.Model):
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    payment_date = models.DateField()
    payment_method = models.CharField(max_length=64)
    reference = models.CharField(max_length=128, blank=True)

    class Meta:
        ordering = ["-payment_date", "-id"]

    def __str__(self):
        return f"{self.invoice_id} {self.amount} on {self.payment_date}"


class PrintDocumentType(models.TextChoices):
    INVOICE = "invoice", "Invoice"
    QUOTATION = "quotation", "Quotation"
    GENERIC = "generic", "Generic"


class PrintFormat(models.Model):
    """
    Printable layout: raw HTML body and optional CSS for browser/PDF rendering.
    """

    name = models.CharField(max_length=255)
    document_type = models.CharField(
        max_length=32,
        choices=PrintDocumentType.choices,
        default=PrintDocumentType.GENERIC,
        db_index=True,
    )
    is_default = models.BooleanField(
        default=False,
        help_text="If set, becomes the only default for this document type.",
    )
    html = models.TextField(help_text="HTML fragment or full document for the printable view.")
    css = models.TextField(blank=True, help_text="Stylesheet text applied with the HTML when printing.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["document_type", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["document_type", "name"],
                name="unique_printformat_name_per_document_type",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.document_type})"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_default:
            PrintFormat.objects.filter(document_type=self.document_type).exclude(pk=self.pk).update(
                is_default=False
            )
