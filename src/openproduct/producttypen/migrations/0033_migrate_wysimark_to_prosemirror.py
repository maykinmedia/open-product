from django.db import migrations
from django.db.models import JSONField, Q, Value

from django_prosemirror.serde import html_to_doc

from openproduct.utils.fields import markdown_to_html

FIELDS = (
    ("ProductType", "interne_opmerkingen", "pm_interne_opmerkingen"),
    ("ProductTypeTranslation", "samenvatting", "pm_samenvatting"),
    ("Thema", "beschrijving", "pm_beschrijving"),
    ("ContentElementTranslation", "content", "pm_content"),
    (
        "ContentElementTranslation",
        "aanvullende_informatie",
        "pm_aanvullende_informatie",
    ),
)


def migrate_wysimark_to_prosemirror(apps, schema_editor):
    """
    Fill the empty prosemirror fields with the markdown of the wysimark fields.

    The wysimark fields are not changed.
    """
    for model_name, markdown_field, prosemirror_field in FIELDS:
        Model = apps.get_model("producttypen", model_name)
        schema = Model._meta.get_field(prosemirror_field).config.schema

        # Saving an instance with an empty prosemirror field stores a json null.
        is_empty = Q(**{f"{prosemirror_field}__isnull": True}) | Q(
            **{prosemirror_field: Value(None, JSONField())}
        )
        rows = (
            Model.objects.filter(is_empty)
            .exclude(**{markdown_field: ""})
            .values_list("pk", markdown_field)
        )
        for pk, markdown in rows:
            doc = html_to_doc(markdown_to_html(markdown), schema=schema)
            # update() skips the save logic of parler and the `update_datum`.
            Model.objects.filter(pk=pk).update(**{prosemirror_field: doc})


class Migration(migrations.Migration):

    dependencies = [
        ("producttypen", "0032_contentelementtranslation_pm_aanvullende_informatie_and_more"),
    ]

    operations = [
        migrations.RunPython(
            migrate_wysimark_to_prosemirror, migrations.RunPython.noop
        ),
    ]
