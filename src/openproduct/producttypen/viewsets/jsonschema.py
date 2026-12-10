from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.utils.translation import gettext_lazy as _

import django_filters
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.exceptions import ValidationError
from rest_framework.viewsets import ModelViewSet

from openproduct.logging.api_tools import AuditTrailViewSetMixin
from openproduct.producttypen.models import JsonSchema
from openproduct.producttypen.serializers import JsonSchemaSerializer
from openproduct.utils.filters import FilterSet


class JsonSchemaFilterSet(FilterSet):
    ordering = django_filters.OrderingFilter(
        fields=("naam", "id"),
        help_text=_("standaard wordt er gesorteerd op naam"),
    )

    class Meta:
        model = JsonSchema
        fields = {"naam": ["exact", "contains"]}


@extend_schema_view(
    list=extend_schema(
        summary="Alle SCHEMA'S opvragen.",
        description="Deze lijst kan gefilterd wordt met query-string parameters.",
    ),
    retrieve=extend_schema(
        summary="Een specifiek SCHEMA opvragen.",
    ),
    create=extend_schema(
        summary="Maak een SCHEMA aan.",
    ),
    update=extend_schema(
        summary="Werk een SCHEMA in zijn geheel bij.",
    ),
    partial_update=extend_schema(
        summary="Werk een SCHEMA deels bij.",
    ),
    destroy=extend_schema(
        summary="Verwijder een SCHEMA.",
    ),
)
class JsonSchemaViewSet(AuditTrailViewSetMixin, ModelViewSet):
    queryset = JsonSchema.objects.all()
    serializer_class = JsonSchemaSerializer
    filterset_class = JsonSchemaFilterSet
    pagination_class = None

    def destroy(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            raise ValidationError(
                {
                    "producttypen": [
                        _(
                            "Dit schema kan niet worden verwijderd omdat het wordt gebruikt door producttypen."
                        )
                    ]
                }
            )
