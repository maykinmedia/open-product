from uuid import uuid4

from django.db import models
from django.utils.translation import gettext_lazy as _

from django_prosemirror.fields import ProsemirrorFieldDocument


class BaseModel(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid4, editable=False)

    class Meta:
        abstract = True


class BasePublishableModel(BaseModel):
    aanmaak_datum = models.DateTimeField(
        verbose_name=_("aanmaak datum"),
        auto_now_add=True,
        help_text=_("De datum waarop het object is aangemaakt."),
    )
    update_datum = models.DateTimeField(
        verbose_name=_("update datum"),
        auto_now=True,
        help_text=_("De datum waarop het object voor het laatst is gewijzigd."),
    )

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        abstract = True


class ProsemirrorTranslationMixin:
    """
    Makes parler detect changes in the prosemirror fields of a `TranslatedFieldsModel`.

    Parler only saves a translation if its field values changed since it was fetched. A
    prosemirror field keeps returning the same document object, also after a new value is
    assigned, so its raw data has to be compared instead.
    """

    def _get_field_values(self):
        return [
            value.raw_data if isinstance(value, ProsemirrorFieldDocument) else value
            for value in super()._get_field_values()  # pyright: ignore[reportAttributeAccessIssue]
        ]
