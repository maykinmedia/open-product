from django.utils.translation import activate, gettext_lazy as _

import django_filters
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import mixins
from rest_framework.decorators import action
from rest_framework.viewsets import GenericViewSet, ModelViewSet
from vng_api_common.utils import get_help_text

from openproduct.logging.api_tools import AuditTrailViewSetMixin
from openproduct.producttypen.models import ContentElement, ContentLabel
from openproduct.producttypen.serializers.content import (
    ContentElementSerializer,
    ContentElementTranslationSerializer,
    ContentLabelSerializer,
)
from openproduct.utils.filters import CharArrayFilter, FilterSet, TranslationFilter
from openproduct.utils.views import TranslatableViewSetMixin


class ContentElementFilterSet(FilterSet):
    content__icontains = TranslationFilter(
        field_name="content",
        lookup_expr="icontains",
        help_text=_("De inhoud van het content element"),
    )

    producttype__naam = TranslationFilter(
        field_name="producttype__naam",
        lookup_expr="exact",
        help_text=_("De Nederlandse naam van het producttype"),
    )

    producttype__themas__naam = django_filters.CharFilter(
        field_name="producttype__themas__naam",
        lookup_expr="exact",
        distinct=True,
        help_text=get_help_text("producttypen.thema", "naam"),
    )

    labels = CharArrayFilter(
        field_name="labels__naam",
        help_text=get_help_text("producttypen.ContentElement", "labels"),
        distinct=True,
    )

    exclude_labels = CharArrayFilter(
        field_name="labels__naam",
        exclude=True,
        help_text=get_help_text("producttypen.ContentElement", "labels"),
    )

    class Meta:
        model = ContentElement
        fields = {
            "producttype__uuid": ["exact"],
            "producttype__code": ["exact"],
            "producttype__zaaktypen__urn": ["exact"],
            "producttype__zaaktypen__url": ["exact"],
            "producttype__themas__uuid": ["exact"],
            "thema__uuid": ["exact"],
            "thema__naam": ["exact"],
        }


class ContentLabelFilterSet(FilterSet):
    ordering = django_filters.OrderingFilter(
        fields=("naam", "id"),
        help_text=_("standaard wordt er gesorteerd op naam"),
    )

    class Meta:
        model = ContentLabel
        fields = {}


@extend_schema_view(
    list=extend_schema(
        summary="Alle CONTENTELEMENTEN opvragen.",
        description="Deze lijst kan gefilterd wordt met query-string parameters.",
    ),
    retrieve=extend_schema(
        summary="Een specifiek CONTENTELEMENT opvragen.",
        parameters=[
            OpenApiParameter(
                name="Accept-Language",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.HEADER,
                description="Optionele taal (`nl`, `en`).",
            )
        ],
    ),
    create=extend_schema(
        summary="Maak een CONTENTELEMENT aan.",
    ),
    update=extend_schema(
        summary="Werk een CONTENTELEMENT in zijn geheel bij.",
    ),
    partial_update=extend_schema(
        summary="Werk een CONTENTELEMENT deels bij.",
    ),
    destroy=extend_schema(
        summary="Verwijder een CONTENTELEMENT.",
    ),
)
class ContentElementViewSet(
    AuditTrailViewSetMixin, TranslatableViewSetMixin, ModelViewSet
):
    queryset = ContentElement.objects.select_related(
        "producttype", "thema"
    ).prefetch_related("translations", "labels")
    serializer_class = ContentElementSerializer
    lookup_field = "uuid"
    filterset_class = ContentElementFilterSet

    def initial(self, request, *args, **kwargs):
        # passing the translated fields to  the create call will set them for the language in the Accept-Language header.
        # but a POST/PUT/PATCH should only set the required language
        # (other languages can be added in the vertaling viewset action)
        if self.action in ["create", "update", "partial_update"]:
            activate("nl")
        return super().initial(request, *args, **kwargs)

    @extend_schema(
        summary="De vertaling van een content element aanpassen.",
        description="nl kan worden aangepast via het model.",
        parameters=[
            OpenApiParameter(
                name="taal",
                required=True,
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
            ),
        ],
    )
    @action(
        detail=True,
        methods=["put"],
        serializer_class=ContentElementTranslationSerializer,
        url_path="vertaling/(?P<taal>[^/.]+)",
    )
    def vertaling(self, request, taal, **kwargs):
        return super().update_vertaling(request, taal, **kwargs)

    @extend_schema(
        summary="De vertaling van een content element verwijderen.",
        description="nl kan niet worden verwijderd.",
        parameters=[
            OpenApiParameter(
                name="taal",
                required=True,
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
            ),
        ],
    )
    @vertaling.mapping.delete
    def delete_vertaling(self, request, taal, **kwargs):
        return super().delete_vertaling(request, taal, **kwargs)


@extend_schema_view(
    list=extend_schema(
        summary="Alle CONTENTELEMENTLABELS opvragen.",
        description="Deze lijst kan gefilterd wordt met query-string parameters.",
    ),
)
class ContentLabelViewSet(mixins.ListModelMixin, GenericViewSet):
    queryset = ContentLabel.objects.all()
    serializer_class = ContentLabelSerializer
    lookup_field = "uuid"
    filterset_class = ContentLabelFilterSet
    pagination_class = None
