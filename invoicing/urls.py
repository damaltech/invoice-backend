from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"users", views.UserViewSet, basename="user")
router.register(r"permissions", views.PermissionViewSet, basename="permission")
router.register(r"groups", views.GroupViewSet, basename="group")
router.register(r"customers", views.CustomerViewSet, basename="customer")
router.register(r"products", views.ProductViewSet, basename="product")
router.register(r"quotations", views.QuotationViewSet, basename="quotation")
router.register(r"quotation-items", views.QuotationItemViewSet, basename="quotation-item")
router.register(r"invoices", views.InvoiceViewSet, basename="invoice")
router.register(r"invoice-items", views.InvoiceItemViewSet, basename="invoice-item")
router.register(r"payments", views.PaymentViewSet, basename="payment")
router.register(r"print-formats", views.PrintFormatViewSet, basename="print-format")

urlpatterns = [
    path("", include(router.urls)),
]
