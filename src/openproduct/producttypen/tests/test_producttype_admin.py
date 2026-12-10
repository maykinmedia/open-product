from datetime import date

from django.test import TestCase

from ..admin.producttype import ProductTypeAdminForm
from ..models import Thema
from ..models.producttype import DoelgroepChoices
from .factories import ThemaFactory, UniformeProductNaamFactory


class TestProductTypeAdminForm(TestCase):
    def setUp(self):
        self.upn = UniformeProductNaamFactory.create()
        self.data = {
            "naam": "test",
            "code": "TEST-123",
            "uniforme_product_naam": self.upn,
            "overheidsproduct": True,
            "beschrijving": "beschrijving",
            "samenvatting": "samenvatting",
            "interne_opmerkingen": "interne opmerkingen",
            "doelgroep": DoelgroepChoices.BURGERS,
        }

    def test_at_least_one_thema_is_required(self):
        form = ProductTypeAdminForm(data=self.data)

        self.assertEqual(form.errors, {"themas": ["Er is minimaal één thema vereist."]})

        ThemaFactory.create()
        form = ProductTypeAdminForm(data=self.data | {"themas": Thema.objects.all()})

        self.assertEqual(form.errors, {})

    def test_publicatie_dates(self):
        ThemaFactory.create()
        data = self.data | {"themas": Thema.objects.all()}

        with self.subTest("same date"):
            form = ProductTypeAdminForm(
                data=data
                | {
                    "publicatie_start_datum": date(2025, 1, 1),
                    "publicatie_eind_datum": date(2025, 1, 1),
                }
            )
            self.assertEqual(
                form.errors,
                {
                    "publicatie_eind_datum": [
                        "De publicatie eind datum van een producttype mag niet op een eerdere of dezelfde dag vallen als de publicate start datum."
                    ]
                },
            )

        with self.subTest("before"):
            form = ProductTypeAdminForm(
                data=data
                | {
                    "publicatie_start_datum": date(2025, 1, 1),
                    "publicatie_eind_datum": date(2024, 1, 1),
                }
            )
            self.assertEqual(
                form.errors,
                {
                    "publicatie_eind_datum": [
                        "De publicatie eind datum van een producttype mag niet op een eerdere of dezelfde dag vallen als de publicate start datum."
                    ]
                },
            )

        with self.subTest("after"):
            form = ProductTypeAdminForm(
                data=data
                | {
                    "publicatie_start_datum": date(2025, 1, 1),
                    "publicatie_eind_datum": date(2025, 1, 10),
                }
            )
            self.assertEqual(form.errors, {})

        with self.subTest("eind datum only"):
            form = ProductTypeAdminForm(
                data=data
                | {
                    "publicatie_eind_datum": date(2025, 1, 10),
                }
            )
            self.assertEqual(
                form.errors,
                {
                    "publicatie_eind_datum": [
                        "De publicatie eind datum kan niet zonder een publicatie start datum worden gezet."
                    ]
                },
            )

        with self.subTest("both not set"):
            form = ProductTypeAdminForm(data=data)
            self.assertEqual(form.errors, {})

    def test_upn_overheidsproduct(self):
        ThemaFactory.create()
        error = {
            "uniforme_product_naam": [
                "Een uniforme product naam is alleen toegestaan (en verplicht) als overheidsproduct 'True' is"
            ]
        }

        with self.subTest("overheidsproduct without upn"):
            data = self.data | {
                "uniforme_product_naam": None,
                "overheidsproduct": True,
                "themas": Thema.objects.all(),
            }
            form = ProductTypeAdminForm(data=data)
            self.assertEqual(form.errors, error)

        with self.subTest("overheidsproduct with upn"):
            data = self.data | {
                "uniforme_product_naam": self.upn,
                "overheidsproduct": True,
                "themas": Thema.objects.all(),
            }
            form = ProductTypeAdminForm(data=data)
            self.assertEqual(form.errors, {})

        with self.subTest("no overheidsproduct without upn"):
            data = self.data | {
                "uniforme_product_naam": None,
                "overheidsproduct": False,
                "themas": Thema.objects.all(),
            }
            form = ProductTypeAdminForm(data=data)
            self.assertEqual(form.errors, {})

        with self.subTest("no overheidsproduct with upn"):
            data = self.data | {
                "uniforme_product_naam": self.upn,
                "overheidsproduct": False,
                "themas": Thema.objects.all(),
            }
            form = ProductTypeAdminForm(data=data)
            self.assertEqual(form.errors, error)
