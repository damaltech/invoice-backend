from django.contrib.auth.models import Group, Permission
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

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
from .serializers import (
    ConvertQuotationToInvoiceSerializer,
    CustomerSerializer,
    GroupSerializer,
    InvoiceItemSerializer,
    InvoiceListSerializer,
    InvoiceSerializer,
    PaymentSerializer,
    PermissionSerializer,
    PrintFormatSerializer,
    ProductSerializer,
    QuotationItemSerializer,
    QuotationListSerializer,
    QuotationSerializer,
    UserSerializer,
)
from .services import create_invoice_from_quotation


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("email").prefetch_related("groups", "user_permissions")
    serializer_class = UserSerializer


class PermissionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Lists Django auth permissions (model-level). Use these ids when assigning
    groups or user_permissions on users.
    """

    queryset = Permission.objects.select_related("content_type").order_by(
        "content_type__app_label",
        "content_type__model",
        "codename",
    )
    serializer_class = PermissionSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        app = self.request.query_params.get("app_label")
        if app is not None:
            qs = qs.filter(content_type__app_label=app)
        model = self.request.query_params.get("model")
        if model is not None:
            qs = qs.filter(content_type__model=model)
        return qs


class GroupViewSet(viewsets.ModelViewSet):
    """
    Manage permission groups. Each group holds a set of permission ids.
    Assign users to groups via PATCH /api/users/{id}/ with "groups": [id, ...].
    """

    queryset = Group.objects.all().order_by("name").prefetch_related("permissions")
    serializer_class = GroupSerializer


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class QuotationViewSet(viewsets.ModelViewSet):
    queryset = Quotation.objects.select_related("customer").prefetch_related("items__product")

    def get_serializer_class(self):
        if self.action == "list":
            return QuotationListSerializer
        return QuotationSerializer

    @action(detail=True, methods=["post"], url_path="convert-to-invoice")
    def convert_to_invoice(self, request, pk=None):
        quotation = self.get_object()
        ser = ConvertQuotationToInvoiceSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            invoice = create_invoice_from_quotation(
                quotation,
                invoice_number=ser.validated_data["invoice_number"],
                invoice_date=ser.validated_data["date"],
                copy_items=True,
            )
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        out = InvoiceSerializer(invoice)
        return Response(out.data, status=status.HTTP_201_CREATED)


class QuotationItemViewSet(viewsets.ModelViewSet):
    queryset = QuotationItem.objects.select_related("quotation", "product")
    serializer_class = QuotationItemSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        qid = self.request.query_params.get("quotation")
        if qid is not None:
            qs = qs.filter(quotation_id=qid)
        return qs


class InvoiceViewSet(viewsets.ModelViewSet):
    queryset = Invoice.objects.select_related("customer", "quotation").prefetch_related("items__product")

    def get_serializer_class(self):
        if self.action == "list":
            return InvoiceListSerializer
        return InvoiceSerializer


class InvoiceItemViewSet(viewsets.ModelViewSet):
    queryset = InvoiceItem.objects.select_related("invoice", "product")
    serializer_class = InvoiceItemSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        iid = self.request.query_params.get("invoice")
        if iid is not None:
            qs = qs.filter(invoice_id=iid)
        return qs


class PaymentViewSet(viewsets.ModelViewSet):
    queryset = Payment.objects.select_related("invoice")
    serializer_class = PaymentSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        iid = self.request.query_params.get("invoice")
        if iid is not None:
            qs = qs.filter(invoice_id=iid)
        return qs


class PrintFormatViewSet(viewsets.ModelViewSet):
    queryset = PrintFormat.objects.all()
    serializer_class = PrintFormatSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        doc = self.request.query_params.get("document_type")
        if doc is not None:
            qs = qs.filter(document_type=doc)
        default_only = self.request.query_params.get("default")
        if default_only is not None and default_only.lower() in ("1", "true", "yes"):
            qs = qs.filter(is_default=True)
        return qs
