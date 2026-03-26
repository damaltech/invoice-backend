from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import InvoiceItem, Payment, QuotationItem
from .services import (
    compute_line_total,
    refresh_invoice_payment_status,
    refresh_invoice_total,
    refresh_quotation_total,
)


@receiver(pre_save, sender=QuotationItem)
def quotation_item_pre_save(sender, instance, **kwargs):
    instance.line_total = compute_line_total(
        instance.quantity,
        instance.unit_price,
        instance.tax_rate,
    )


@receiver(post_save, sender=QuotationItem)
def quotation_item_post_save(sender, instance, **kwargs):
    refresh_quotation_total(instance.quotation_id)


@receiver(post_delete, sender=QuotationItem)
def quotation_item_post_delete(sender, instance, **kwargs):
    refresh_quotation_total(instance.quotation_id)


@receiver(pre_save, sender=InvoiceItem)
def invoice_item_pre_save(sender, instance, **kwargs):
    instance.line_total = compute_line_total(
        instance.quantity,
        instance.unit_price,
        instance.tax_rate,
    )


@receiver(post_save, sender=InvoiceItem)
def invoice_item_post_save(sender, instance, **kwargs):
    refresh_invoice_total(instance.invoice_id)
    refresh_invoice_payment_status(instance.invoice_id)


@receiver(post_delete, sender=InvoiceItem)
def invoice_item_post_delete(sender, instance, **kwargs):
    refresh_invoice_total(instance.invoice_id)
    refresh_invoice_payment_status(instance.invoice_id)


@receiver(post_save, sender=Payment)
def payment_post_save(sender, instance, **kwargs):
    refresh_invoice_payment_status(instance.invoice_id)


@receiver(post_delete, sender=Payment)
def payment_post_delete(sender, instance, **kwargs):
    refresh_invoice_payment_status(instance.invoice_id)
