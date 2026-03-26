from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from invoicing.models import (
    Customer,
    Invoice,
    InvoiceItem,
    Payment,
    Product,
    Quotation,
    QuotationItem,
    QuotationStatus,
    User,
)
from invoicing.services import create_invoice_from_quotation


class Command(BaseCommand):
    help = "Load sample users, customers, products, quotations, invoices, and payments."

    @transaction.atomic
    def handle(self, *args, **options):
        users = [
            ("admin@company.com", "Admin User", "admin"),
            ("sales@company.com", "Ahmed Sales", "sales"),
            ("account@company.com", "Fatima Accountant", "accountant"),
        ]
        for email, name, role in users:
            u, created = User.objects.get_or_create(
                email=email,
                defaults={"name": name, "role": role},
            )
            if created:
                u.set_password("demo12345")
                u.save()
                self.stdout.write(self.style.SUCCESS(f"Created user {email}"))
            else:
                self.stdout.write(f"User exists: {email}")

        customers_data = [
            ("Hassan Ali", "+252612345678", "hassan@email.com", "Mogadishu"),
            ("Amina Yusuf", "+252619876543", "amina@email.com", "Hargeisa"),
            ("Abdi Noor", "+252615551234", "abdi@email.com", "Bosaso"),
        ]
        customers = []
        for name, phone, email, address in customers_data:
            c, _ = Customer.objects.get_or_create(
                name=name,
                defaults={"phone": phone, "email": email, "address": address},
            )
            customers.append(c)

        products_data = [
            ("Dental Cleaning", "Basic dental cleaning service", Decimal("30"), Decimal("0")),
            ("Dental Crown", "Ceramic crown installation", Decimal("200"), Decimal("5")),
            ("Consultation", "Doctor consultation", Decimal("15"), Decimal("0")),
        ]
        products = []
        for name, desc, price, tax in products_data:
            p, _ = Product.objects.get_or_create(
                name=name,
                defaults={"description": desc, "price": price, "tax_percent": tax},
            )
            products.append(p)

        crown = products[1]
        cleaning = products[0]
        consult = products[2]

        q1, _ = Quotation.objects.get_or_create(
            quotation_number="Q-1001",
            defaults={
                "customer": customers[0],
                "date": date(2026, 2, 1),
                "status": QuotationStatus.SENT,
            },
        )
        q2, _ = Quotation.objects.get_or_create(
            quotation_number="Q-1002",
            defaults={
                "customer": customers[1],
                "date": date(2026, 2, 5),
                "status": QuotationStatus.ACCEPTED,
            },
        )
        q3, _ = Quotation.objects.get_or_create(
            quotation_number="Q-1003",
            defaults={
                "customer": customers[2],
                "date": date(2026, 2, 10),
                "status": QuotationStatus.DRAFT,
            },
        )

        if not q1.items.exists():
            QuotationItem.objects.create(
                quotation=q1,
                product=crown,
                quantity=1,
                unit_price=crown.price,
                tax_rate=Decimal("0"),
            )
            QuotationItem.objects.create(
                quotation=q1,
                product=cleaning,
                quantity=1,
                unit_price=cleaning.price,
                tax_rate=Decimal("0"),
            )
            self.stdout.write(self.style.SUCCESS("Added items to Q-1001"))

        if not q2.items.exists():
            QuotationItem.objects.create(
                quotation=q2,
                product=crown,
                quantity=1,
                unit_price=crown.price,
                tax_rate=Decimal("0"),
            )
            self.stdout.write(self.style.SUCCESS("Added items to Q-1002"))

        if not q3.items.exists():
            QuotationItem.objects.create(
                quotation=q3,
                product=consult,
                quantity=1,
                unit_price=consult.price,
                tax_rate=Decimal("0"),
            )
            self.stdout.write(self.style.SUCCESS("Added items to Q-1003"))

        if not Invoice.objects.filter(invoice_number="INV-2001").exists():
            create_invoice_from_quotation(
                q2,
                invoice_number="INV-2001",
                invoice_date=date(2026, 2, 6),
                copy_items=True,
            )
            self.stdout.write(self.style.SUCCESS("Created invoice INV-2001 from Q-1002"))

        inv2, created2 = Invoice.objects.get_or_create(
            invoice_number="INV-2002",
            defaults={
                "customer": customers[0],
                "quotation": None,
                "date": date(2026, 2, 7),
            },
        )
        if created2 and not inv2.items.exists():
            InvoiceItem.objects.create(
                invoice=inv2,
                product=crown,
                quantity=1,
                unit_price=crown.price,
                tax_rate=Decimal("0"),
            )
            InvoiceItem.objects.create(
                invoice=inv2,
                product=cleaning,
                quantity=1,
                unit_price=cleaning.price,
                tax_rate=Decimal("0"),
            )
            self.stdout.write(self.style.SUCCESS("Created invoice INV-2002 with two lines"))

        inv2 = Invoice.objects.get(invoice_number="INV-2002")
        if not inv2.payments.exists():
            Payment.objects.create(
                invoice=inv2,
                amount=Decimal("230.00"),
                payment_date=date(2026, 2, 3),
                payment_method="EVC Plus",
                reference="TX12345",
            )
            self.stdout.write(self.style.SUCCESS("Added sample payment to INV-2002"))

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
