from decimal import Decimal

from django.db import transaction
from django.db.models import Sum

from .models import (
    Invoice,
    InvoiceItem,
    InvoiceStatus,
    Payment,
    Quotation,
    QuotationItem,
    QuotationStatus,
)


def _quantize_money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))


def compute_line_total(quantity: int, unit_price: Decimal, tax_rate_percent: Decimal) -> Decimal:
    """Line total = qty * unit_price * (1 + tax/100)."""
    gross = Decimal(quantity) * unit_price
    factor = Decimal("1") + (tax_rate_percent / Decimal("100"))
    return _quantize_money(gross * factor)


def refresh_quotation_total(quotation_id: int) -> None:
    total = (
        QuotationItem.objects.filter(quotation_id=quotation_id).aggregate(
            s=Sum("line_total")
        )["s"]
        or Decimal("0")
    )
    Quotation.objects.filter(pk=quotation_id).update(total_amount=_quantize_money(total))


def refresh_invoice_total(invoice_id: int) -> None:
    total = (
        InvoiceItem.objects.filter(invoice_id=invoice_id).aggregate(s=Sum("line_total"))["s"]
        or Decimal("0")
    )
    Invoice.objects.filter(pk=invoice_id).update(total_amount=_quantize_money(total))


def refresh_invoice_payment_status(invoice_id: int) -> None:
    inv = Invoice.objects.filter(pk=invoice_id).only("total_amount").first()
    if not inv:
        return
    paid = (
        Payment.objects.filter(invoice_id=invoice_id).aggregate(s=Sum("amount"))["s"]
        or Decimal("0")
    )
    paid = _quantize_money(paid)
    total = _quantize_money(inv.total_amount)
    if paid <= 0:
        status = InvoiceStatus.UNPAID
    elif paid >= total:
        status = InvoiceStatus.PAID
    else:
        status = InvoiceStatus.PARTIAL
    Invoice.objects.filter(pk=invoice_id).update(status=status)


@transaction.atomic
def create_invoice_from_quotation(
    quotation: Quotation,
    *,
    invoice_number: str,
    invoice_date,
    copy_items: bool = True,
) -> Invoice:
    """
    Create an invoice from an accepted quotation and optionally copy line items.
    Totals are derived from invoice items; payment status starts as unpaid.
    """
    if quotation.status != QuotationStatus.ACCEPTED:
        raise ValueError("Only accepted quotations can be converted to an invoice.")

    inv = Invoice.objects.create(
        invoice_number=invoice_number,
        customer=quotation.customer,
        quotation=quotation,
        date=invoice_date,
        status=InvoiceStatus.UNPAID,
        total_amount=Decimal("0.00"),
    )
    if copy_items:
        for qi in quotation.items.select_related("product"):
            InvoiceItem.objects.create(
                invoice=inv,
                product=qi.product,
                plan_label=qi.plan_label,
                line_description=qi.line_description,
                quantity=qi.quantity,
                unit_price=qi.unit_price,
                tax_rate=qi.tax_rate,
                line_total=qi.line_total,
            )
        refresh_invoice_total(inv.pk)
        refresh_invoice_payment_status(inv.pk)
    return inv


