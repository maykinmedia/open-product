from django.db import models
from django.utils.translation import gettext_lazy as _

import reversion
from tree_queries.query import TreeQuerySet

from openproduct.producttypen.models.validators import (
    check_for_circular_reference,
    validate_thema_gepubliceerd_state,
)
from openproduct.utils.models import BasePublishableModel


@reversion.register(follow=("hoofd_thema",), exclude=("parent",))
class Thema(BasePublishableModel):
    naam = models.CharField(
        verbose_name=_("naam"), max_length=255, help_text=_("Naam van het thema.")
    )

    hoofd_thema = models.ForeignKey(
        "self",
        verbose_name=_("hoofd thema"),
        help_text=_("Het hoofd thema waaronder dit thema valt."),
        related_name="sub_themas",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        # django-tree-queries writes the parent column as ``parent_id`` in its SQL.
        db_column="parent_id",
    )

    # Alias of ``hoofd_thema`` for django-tree-queries, which requires a field named
    # ``parent``. It has no column of its own.
    parent = models.ForeignObject(
        "self",
        on_delete=models.DO_NOTHING,
        from_fields=["hoofd_thema"],
        to_fields=["id"],
        related_name="+",
        null=True,
        blank=True,
        editable=False,
        serialize=False,
    )

    beschrijving = models.TextField(
        verbose_name=_("beschrijving"),
        blank=True,
        default="",
        help_text=_("Beschrijving van het thema, ondersteund markdown format."),
    )

    gepubliceerd = models.BooleanField(
        verbose_name=_("gepubliceerd"),
        default=False,
        help_text=_("Geeft aan of het thema getoond kan worden."),
    )

    objects = TreeQuerySet.as_manager()

    class Meta:
        verbose_name = _("thema")
        verbose_name_plural = _("thema's")
        ordering = ("-id",)

    def __str__(self):
        return self.naam

    def clean(self):
        if self.pk:
            check_for_circular_reference(self, self.hoofd_thema)

            validate_thema_gepubliceerd_state(
                self.hoofd_thema, self.gepubliceerd, self.sub_themas
            )
