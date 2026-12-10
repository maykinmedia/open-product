from django.utils.translation import gettext_lazy as _

import django_filters
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.viewsets import ModelViewSet

from openproduct.logging.api_tools import AuditTrailViewSetMixin
from openproduct.producttypen.models import FacetType
from openproduct.producttypen.serializers import FacetTypeSerializer


class FacetTypeFilterSet(filters.FilterSet):
    waarden__uuid = filters.UUIDFilter(
        field_name="waarden__uuid",
        help_text=_("Facettypen met een facetwaarde met deze uuid"),
    )
    waarden__naam = filters.CharFilter(
        field_name="waarden__naam",
        help_text=_("Filter facettypen op basis van de naam van een facetwaarde."),
    )
    waarden__actief = filters.BooleanFilter(
        field_name="waarden__actief",
        help_text=_(
            "Filter facettypen op basis van de actieve status van een facetwaarde."
        ),
        distinct=True,
    )

    ordering = django_filters.OrderingFilter(
        fields=("naam", "id"),
        help_text=_("standaard wordt er gesorteerd op naam"),
    )

    class Meta:
        model = FacetType
        fields = {
            "uuid": ["exact"],
            "naam": ["iexact"],
            "facetteerbaar": ["exact"],
            "meervoudig_toegestaan": ["exact"],
            "verplicht": ["exact"],
        }


@extend_schema_view(
    list=extend_schema(
        summary="Alle facetten opvragen.",
        description="Deze lijst kan gefilterd worden met query-string parameters.",
    ),
    retrieve=extend_schema(
        summary="Een specifieke facet opvragen.",
    ),
    create=extend_schema(
        summary="Maak een facet aan.",
    ),
    update=extend_schema(
        summary="Werk een facet in zijn geheel bij.",
    ),
    partial_update=extend_schema(
        summary="Werk een facet deels bij.",
        description="Als waarden in een patch request wordt meegegeven wordt deze lijst geheel overschreven.",
    ),
    destroy=extend_schema(
        summary="Verwijder een facet.",
    ),
)
class FacetTypeViewSet(AuditTrailViewSetMixin, ModelViewSet):
    queryset = FacetType.objects.prefetch_related("waarden")
    serializer_class = FacetTypeSerializer
    lookup_field = "uuid"
    filterset_class = FacetTypeFilterSet
    pagination_class = None
