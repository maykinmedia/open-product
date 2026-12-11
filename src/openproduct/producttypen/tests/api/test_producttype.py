import datetime
from datetime import date
from uuid import uuid4

from django.contrib.contenttypes.models import ContentType
from django.urls import reverse, reverse_lazy
from django.utils.translation import gettext as _

from freezegun import freeze_time
from rest_framework import status
from rest_framework.test import APIClient
from reversion.models import Version
from vng_api_common.tests import get_validation_errors

from openproduct.locaties.tests.factories import (
    ContactFactory,
    LocatieFactory,
    OrganisatieFactory,
)
from openproduct.logging.constants import Events
from openproduct.logging.models import TimelineLogProxy
from openproduct.producten.tests.factories import ProductFactory
from openproduct.producttypen.models import (
    ExterneCode,
    Link,
    Parameter,
    Proces,
    ProductType,
    ProductTypeOrganisatie,
    SubType,
    VerzoekType,
    ZaakType,
)
from openproduct.producttypen.models.enums import (
    ContactRolChoices,
    DoelgroepChoices,
    OrganisatieRolChoices,
)
from openproduct.producttypen.tests.factories import (
    BestandFactory,
    ContentElementFactory,
    ExterneCodeFactory,
    FacetTypeFactory,
    JsonSchemaFactory,
    LinkFactory,
    ParameterFactory,
    PrijsFactory,
    PrijsOptieFactory,
    PrijsRegelFactory,
    ProcesFactory,
    ProductTypeFactory,
    SubTypeFactory,
    ThemaFactory,
    UniformeProductNaamFactory,
    VerzoekTypeFactory,
    ZaakTypeFactory,
)
from openproduct.urn.models import UrnMappingConfig
from openproduct.utils.tests.cases import BaseApiTestCase


class TestProducttypeViewSet(BaseApiTestCase):
    is_superuser = True
    path = reverse_lazy("producttype-list")

    def setUp(self):
        super().setUp()
        self.upn = UniformeProductNaamFactory.create()
        self.thema = ThemaFactory()

        UrnMappingConfig.objects.create(
            urn="urn:nld:maykin:openzaak:ztc:verzoektype",
            url="https://gemeente-a.zgw.nl/verzoektypen",
        )

        UrnMappingConfig.objects.create(
            urn="urn:nld:maykin:openzaak:ztc:zaaktype",
            url="https://gemeente-a.zgw.nl/zaaktypen",
        )

        UrnMappingConfig.objects.create(
            urn="urn:nld:maykin:openzaak:ztc:proces",
            url="https://gemeente-a.zgw.nl/processen",
        )

        self.data = {
            "naam": "test-producttype",
            "code": "PT-12345",
            "samenvatting": "test",
            "uniforme_product_naam": self.upn.naam,
            "doelgroep": DoelgroepChoices.BURGERS,
            "thema_uuids": [self.thema.uuid],
        }

    def detail_path(self, producttype):
        return reverse("producttype-detail", args=[producttype.uuid])

    def test_read_producttype_without_credentials_returns_error(self):
        response = APIClient().get(self.path)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_required_fields(self):
        response = self.client.post(self.path, {})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "naam")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "required")
        self.assertEqual(
            error["reason"],
            "Dit veld is verplicht.",
        )
        error = get_validation_errors(response, "thema_uuids")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "required")
        self.assertEqual(
            error["reason"],
            "Dit veld is verplicht.",
        )
        error = get_validation_errors(response, "samenvatting")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "required")
        self.assertEqual(
            error["reason"],
            "Dit veld is verplicht.",
        )
        error = get_validation_errors(response, "code")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "required")
        self.assertEqual(
            error["reason"],
            "Dit veld is verplicht.",
        )
        error = get_validation_errors(response, "doelgroep")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "required")
        self.assertEqual(
            error["reason"],
            "Dit veld is verplicht.",
        )

    def test_create_minimal_producttype(self):
        response = self.client.post(self.path, self.data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ProductType.objects.count(), 1)

        producttype = ProductType.objects.first()
        thema = producttype.themas.first()
        expected_data = {
            "uuid": str(producttype.uuid),
            "naam": producttype.naam,
            "code": producttype.code,
            "samenvatting": producttype.samenvatting,
            "interne_opmerkingen": producttype.interne_opmerkingen,
            "taal": "nl",
            "uniforme_product_naam": producttype.uniforme_product_naam.naam,
            "overheidsproduct": True,
            "subtypen": [],
            "doelgroep": "burgers",
            "toegestane_statussen": [],
            "verbruiksobject_schema": None,
            "dataobject_schema": None,
            "prijzen": [],
            "links": [],
            "acties": [],
            "bestanden": [],
            "locaties": [],
            "organisaties": [],
            "eigenaar": None,
            "contacten": [],
            "externe_codes": [],
            "parameters": [],
            "zaaktypen": [],
            "verzoektypen": [],
            "processen": [],
            "gepubliceerd": False,
            "aanmaak_datum": producttype.aanmaak_datum.astimezone().isoformat(),
            "update_datum": producttype.update_datum.astimezone().isoformat(),
            "publicatie_start_datum": None,
            "publicatie_eind_datum": None,
            "keywords": [],
            "facetwaarden": [],
            "themas": [
                {
                    "uuid": str(thema.uuid),
                    "naam": thema.naam,
                    "gepubliceerd": True,
                    "aanmaak_datum": thema.aanmaak_datum.astimezone().isoformat(),
                    "update_datum": thema.update_datum.astimezone().isoformat(),
                    "beschrijving": thema.beschrijving,
                    "hoofd_thema": thema.hoofd_thema,
                }
            ],
        }
        self.assertEqual(response.data, expected_data)

    def test_create_producttype_with_language_header(self):
        for i, header in enumerate(
            [{"Accept-Language": "en"}, {"Content-Language": "en"}]
        ):
            with self.subTest(f"{header} should set default language only"):
                unique_code = f"T-123-{i}"
                print("test-code", unique_code)
                data = self.data | {"code": unique_code}

                response = self.client.post(self.path, data, headers=header)

                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                self.assertEqual(response.data["taal"], "nl")
                self.assertEqual(response.data["naam"], self.data["naam"])
                self.assertEqual(response.headers["Content-Language"], "nl")

                producttype = ProductType.objects.get(uuid=response.data["uuid"])
                producttype.set_current_language("nl")
                self.assertEqual(producttype.naam, self.data["naam"])

    def test_create_producttype_without_thema_returns_error(self):
        data = self.data.copy()
        data["thema_uuids"] = []
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        thema_error = get_validation_errors(response, "thema_uuids")
        self.assertIsNotNone(thema_error)
        self.assertEqual(thema_error["code"], "invalid")
        self.assertEqual(thema_error["reason"], _("Er is minimaal één thema vereist."))

    def test_create_producttype_with_location(self):
        locatie = LocatieFactory.create()

        data = self.data | {"locatie_uuids": [locatie.uuid]}
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ProductType.objects.count(), 1)
        self.assertEqual(
            list(ProductType.objects.values_list("locaties__naam", flat=True)),
            [locatie.naam],
        )

    def test_create_producttype_with_organisatie(self):
        organisatie = OrganisatieFactory.create()

        data = self.data | {
            "organisaties": [
                {
                    "organisatie_uuid": organisatie.uuid,
                    "rol": OrganisatieRolChoices.LEVERANCIER,
                }
            ]
        }
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ProductType.objects.count(), 1)
        self.assertEqual(
            list(
                ProductType.objects.values_list(
                    "producttype_organisaties__organisatie__naam",
                    "producttype_organisaties__rol",
                )
            ),
            [(organisatie.naam, OrganisatieRolChoices.LEVERANCIER)],
        )
        self.assertEqual(
            response.data["organisaties"][0]["organisatie"]["uuid"],
            str(organisatie.uuid),
        )
        self.assertEqual(
            response.data["organisaties"][0]["rol"], OrganisatieRolChoices.LEVERANCIER
        )

    def test_create_producttype_with_contact(self):
        contact = ContactFactory.create()

        data = self.data | {
            "contacten": [
                {
                    "contact_uuid": contact.uuid,
                    "rol": ContactRolChoices.RELATIEMANAGER,
                }
            ]
        }
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ProductType.objects.count(), 1)
        self.assertEqual(
            list(
                ProductType.objects.values_list(
                    "producttype_contacten__contact__naam",
                    "producttype_contacten__rol",
                )
            ),
            [(contact.naam, ContactRolChoices.RELATIEMANAGER)],
        )

    def test_create_producttype_with_toegestane_statussen(self):
        response = self.client.post(
            self.path, self.data | {"toegestane_statussen": ["gereed"]}
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ProductType.objects.count(), 1)
        self.assertEqual(response.data["toegestane_statussen"], ["gereed"])

    def test_create_producttype_with_non_existent_toegestane_statussen(self):
        response = self.client.post(
            self.path, self.data | {"toegestane_statussen": ["in aanvraag"]}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "toegestane_statussen.0")
        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "invalid_choice")
        self.assertEqual(
            error["reason"],
            _('"in aanvraag" is een ongeldige keuze.'),
        )

    def test_create_producttype_with_None_toegestane_statussen(self):
        response = self.client.post(
            self.path, self.data | {"toegestane_statussen": [None]}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "toegestane_statussen.0")
        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "null")
        self.assertEqual(
            error["reason"],
            _("Dit veld mag niet leeg zijn."),
        )

    def test_create_producttype_with_duplicate_externe_code_systemen_returns_error(
        self,
    ):
        data = self.data | {
            "externe_codes": [
                {"naam": "ISO", "code": "123"},
                {"naam": "ISO", "code": "123"},
            ],
        }
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "externe_codes")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "unique")
        self.assertEqual(
            error["reason"],
            "Er bestaat al een externe code met de naam ISO voor dit ProductType.",
        )

    def test_create_producttype_with_duplicate_parameter_names_returns_error(
        self,
    ):
        data = self.data | {
            "parameters": [
                {"naam": "doelgroep", "waarde": "inwoners"},
                {"naam": "doelgroep", "waarde": "bedrijven"},
            ],
        }
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "parameters")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "unique")
        self.assertEqual(
            error["reason"],
            "Er bestaat al een parameter met de naam doelgroep voor dit ProductType.",
        )

    def test_create_product_with_external_objects(self):
        data = self.data | {
            "zaaktypen": [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:zaaktype:uuid:d42613cd-ee22-4455-808c-c19c7b8442a1"
                }
            ],
            "verzoektypen": [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:verzoektype:uuid:d42613cd-ee22-4455-808c-c19c7b8442a1"
                }
            ],
            "processen": [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:proces:uuid:d42613cd-ee22-4455-808c-c19c7b8442a1"
                }
            ],
        }
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(VerzoekType.objects.count(), 1)
        self.assertEqual(
            VerzoekType.objects.first().url,
            "https://gemeente-a.zgw.nl/verzoektypen/d42613cd-ee22-4455-808c-c19c7b8442a1",
        )
        self.assertEqual(ZaakType.objects.count(), 1)
        self.assertEqual(
            ZaakType.objects.first().url,
            "https://gemeente-a.zgw.nl/zaaktypen/d42613cd-ee22-4455-808c-c19c7b8442a1",
        )
        self.assertEqual(Proces.objects.count(), 1)
        self.assertEqual(
            Proces.objects.first().url,
            "https://gemeente-a.zgw.nl/processen/d42613cd-ee22-4455-808c-c19c7b8442a1",
        )

    def test_create_product_with_duplicate_verzoektypen(self):
        with self.subTest("duplicate urns"):
            verzoektypen = [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:verzoektype:uuid:d42613cd-ee22-4455-808c-c19c7b8442a1"
                },
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:verzoektype:uuid:d42613cd-ee22-4455-808c-c19c7b8442a1"
                },
            ]
            data = self.data | {"verzoektypen": verzoektypen}
            response = self.client.post(self.path, data)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        with self.subTest("duplicate urls"):
            verzoektypen = [
                {
                    "https://gemeente-a.zgw.nl/verzoektypen/d42613cd-ee22-4455-808c-c19c7b8442a1",
                },
                {
                    "https://gemeente-a.zgw.nl/verzoektypen/d42613cd-ee22-4455-808c-c19c7b8442a1",
                },
            ]
            data = self.data | {"verzoektypen": verzoektypen}
            response = self.client.post(self.path, data)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_product_with_duplicate_zaaktypen(self):
        with self.subTest("duplicate urns"):
            zaaktypen = [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:zaaktype:uuid:d42613cd-ee22-4455-808c-c19c7b8442a1"
                },
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:zaaktype:uuid:d42613cd-ee22-4455-808c-c19c7b8442a1"
                },
            ]
            data = self.data | {"zaaktypen": zaaktypen}
            response = self.client.post(self.path, data)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        with self.subTest("duplicate urls"):
            zaaktypen = [
                {
                    "url": "https://gemeente-a.zgw.nl/zaaktypen/d42613cd-ee22-4455-808c-c19c7b8442a1"
                },
                {
                    "url": "https://gemeente-a.zgw.nl/zaaktypen/d42613cd-ee22-4455-808c-c19c7b8442a1"
                },
            ]
            data = self.data | {"zaaktypen": zaaktypen}
            response = self.client.post(self.path, data)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_product_with_duplicate_processen(self):
        with self.subTest("duplicate urns"):
            processen = [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:proces:uuid:d42613cd-ee22-4455-808c-c19c7b8442a1"
                },
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:proces:uuid:d42613cd-ee22-4455-808c-c19c7b8442a1"
                },
            ]
            data = self.data | {"processen": processen}
            response = self.client.post(self.path, data)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        with self.subTest("duplicate urls"):
            processen = [
                {
                    "url": "https://gemeente-a.zgw.nl/processen/d42613cd-ee22-4455-808c-c19c7b8442a1"
                },
                {
                    "url": "https://gemeente-a.zgw.nl/processen/d42613cd-ee22-4455-808c-c19c7b8442a1"
                },
            ]
            data = self.data | {"processen": processen}
            response = self.client.post(self.path, data)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_producttype_with_duplicate_uuids_returns_error(self):
        thema = ThemaFactory.create()

        locatie = LocatieFactory.create()

        facetwaarde = FacetTypeFactory.create(
            waarden=1, meervoudig_toegestaan=True
        ).waarden.get()

        data = self.data | {
            "thema_uuids": [thema.uuid, thema.uuid],
            "locatie_uuids": [locatie.uuid, locatie.uuid],
            "facetwaarden_uuids": [facetwaarde.uuid, facetwaarde.uuid],
        }

        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "thema_uuids")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "invalid")
        self.assertEqual(
            error["reason"],
            _("Dubbel uuid: {} op index 1.").format(thema.uuid),
        )
        error = get_validation_errors(response, "locatie_uuids")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "invalid")
        self.assertEqual(
            error["reason"],
            _("Dubbel uuid: {} op index 1.").format(locatie.uuid),
        )
        error = get_validation_errors(response, "facetwaarden_uuids")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "invalid")
        self.assertEqual(
            error["reason"],
            _("Dubbel uuid: {} op index 1.").format(facetwaarde.uuid),
        )

    def test_create_complete_producttype(self):
        locatie = LocatieFactory.create()
        organisatie = OrganisatieFactory.create()
        contact = ContactFactory.create()
        schema = JsonSchemaFactory.create(
            naam="test",
            schema={
                "type": "object",
                "properties": {"uren": {"type": "number"}},
                "required": ["uren"],
            },
        )

        data = self.data | {
            "locatie_uuids": [locatie.uuid],
            "organisaties": [
                {
                    "organisatie_uuid": organisatie.uuid,
                    "rol": OrganisatieRolChoices.LEVERANCIER,
                }
            ],
            "contacten": [
                {
                    "contact_uuid": contact.uuid,
                    "rol": ContactRolChoices.RELATIEMANAGER,
                }
            ],
            "externe_codes": [{"naam": "ISO", "code": "123"}],
            "parameters": [{"naam": "doelgroep", "waarde": "inwoners"}],
            "verbruiksobject_schema_naam": schema.naam,
            "dataobject_schema_naam": schema.naam,
        }
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(ProductType.objects.count(), 1)

        producttype = ProductType.objects.first()
        thema = producttype.themas.first()

        expected_data = {
            "uuid": str(producttype.uuid),
            "naam": producttype.naam,
            "code": producttype.code,
            "samenvatting": producttype.samenvatting,
            "interne_opmerkingen": producttype.interne_opmerkingen,
            "taal": "nl",
            "uniforme_product_naam": producttype.uniforme_product_naam.naam,
            "overheidsproduct": True,
            "subtypen": [],
            "doelgroep": "burgers",
            "verbruiksobject_schema": {
                "naam": "test",
                "schema": {
                    "type": "object",
                    "properties": {"uren": {"type": "number"}},
                    "required": ["uren"],
                },
            },
            "dataobject_schema": {
                "naam": "test",
                "schema": {
                    "type": "object",
                    "properties": {"uren": {"type": "number"}},
                    "required": ["uren"],
                },
            },
            "toegestane_statussen": [],
            "prijzen": [],
            "links": [],
            "acties": [],
            "bestanden": [],
            "locaties": [
                {
                    "uuid": str(locatie.uuid),
                    "naam": locatie.naam,
                    "email": locatie.email,
                    "telefoonnummer": locatie.telefoonnummer,
                    "straat": locatie.straat,
                    "huisnummer": locatie.huisnummer,
                    "postcode": locatie.postcode,
                    "stad": locatie.stad,
                }
            ],
            "organisaties": [
                {
                    "rol": OrganisatieRolChoices.LEVERANCIER,
                    "organisatie": {
                        "uuid": str(organisatie.uuid),
                        "code": str(organisatie.code),
                        "naam": organisatie.naam,
                        "email": organisatie.email,
                        "telefoonnummer": organisatie.telefoonnummer,
                        "straat": organisatie.straat,
                        "huisnummer": organisatie.huisnummer,
                        "postcode": organisatie.postcode,
                        "stad": organisatie.stad,
                    },
                },
            ],
            "eigenaar": None,
            "contacten": [
                {
                    "rol": ContactRolChoices.RELATIEMANAGER,
                    "contact": {
                        "uuid": str(contact.uuid),
                        "naam": contact.naam,
                        "email": contact.email,
                        "telefoonnummer": contact.telefoonnummer,
                        "rol": contact.rol,
                        "organisatie": {
                            "uuid": str(contact.organisatie.uuid),
                            "code": str(contact.organisatie.code),
                            "naam": contact.organisatie.naam,
                            "email": contact.organisatie.email,
                            "telefoonnummer": contact.organisatie.telefoonnummer,
                            "straat": contact.organisatie.straat,
                            "huisnummer": contact.organisatie.huisnummer,
                            "postcode": contact.organisatie.postcode,
                            "stad": contact.organisatie.stad,
                        },
                    },
                }
            ],
            "externe_codes": [{"naam": "ISO", "code": "123"}],
            "parameters": [{"naam": "doelgroep", "waarde": "inwoners"}],
            "zaaktypen": [],
            "verzoektypen": [],
            "processen": [],
            "gepubliceerd": False,
            "aanmaak_datum": producttype.aanmaak_datum.astimezone().isoformat(),
            "update_datum": producttype.update_datum.astimezone().isoformat(),
            "publicatie_start_datum": None,
            "publicatie_eind_datum": None,
            "keywords": [],
            "facetwaarden": [],
            "themas": [
                {
                    "uuid": str(thema.uuid),
                    "naam": thema.naam,
                    "gepubliceerd": True,
                    "aanmaak_datum": thema.aanmaak_datum.astimezone().isoformat(),
                    "update_datum": thema.update_datum.astimezone().isoformat(),
                    "beschrijving": thema.beschrijving,
                    "hoofd_thema": thema.hoofd_thema,
                }
            ],
        }
        self.assertEqual(response.data, expected_data)

    def test_create_producttype_creates_log_and_history(self):
        response = self.client.post(self.path, self.data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ProductType.objects.count(), 1)

        producttype = ProductType.objects.get()

        log = TimelineLogProxy.objects.filter(
            content_type__exact=ContentType.objects.get_for_model(producttype).pk,
            object_id=producttype.pk,
        ).get()

        self.assertEqual(log.event, Events.create)
        self.assertEqual(Version.objects.get_for_object(producttype).count(), 1)

    @freeze_time("2024-01-01")
    def test_create_producttype_with_publicatie_dates(self):
        with self.subTest("einddatum only"):
            response = self.client.post(
                self.path,
                self.data
                | {
                    "publicatie_eind_datum": datetime.date(2024, 1, 1),
                },
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        with self.subTest("einddatum before startdatum"):
            response = self.client.post(
                self.path,
                self.data
                | {
                    "publicatie_start_datum": datetime.date(2025, 1, 1),
                    "publicatie_eind_datum": datetime.date(2024, 1, 1),
                },
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        with self.subTest("gepubliceerd startdatum only"):
            response = self.client.post(
                self.path,
                self.data
                | {
                    "publicatie_start_datum": datetime.date(2024, 1, 1),
                },
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            self.assertEqual(response.data["gepubliceerd"], True)

        with self.subTest("gepubliceerd start & einddatum"):
            response = self.client.post(
                self.path,
                self.data
                | {
                    "code": "ABC",
                    "publicatie_start_datum": datetime.date(2024, 1, 1),
                    "publicatie_eind_datum": datetime.date(2024, 1, 10),
                },
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            self.assertEqual(response.data["gepubliceerd"], True)

        with self.subTest("old start & einddatum"):
            response = self.client.post(
                self.path,
                self.data
                | {
                    "code": "DEF",
                    "publicatie_start_datum": datetime.date(2022, 1, 1),
                    "publicatie_eind_datum": datetime.date(2023, 1, 10),
                },
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            self.assertEqual(response.data["gepubliceerd"], False)

    def test_create_producttype_with_upn_and_overheidsproduct(self):
        error_reason = _(
            "Een uniforme product naam is alleen toegestaan (en verplicht) als overheidsproduct 'True' is"
        )

        with self.subTest("overheidsproduct without upn"):
            response = self.client.post(
                self.path,
                self.data | {"uniforme_product_naam": None, "overheidsproduct": True},
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            error = get_validation_errors(response, "uniforme_product_naam")
            self.assertEqual(error["reason"], error_reason)

        with self.subTest("overheidsproduct with upn"):
            response = self.client.post(
                self.path,
                self.data | {"code": "PT-1", "overheidsproduct": True},
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        with self.subTest("no overheidsproduct without upn"):
            response = self.client.post(
                self.path,
                self.data
                | {
                    "code": "PT-2",
                    "uniforme_product_naam": None,
                    "overheidsproduct": False,
                },
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        with self.subTest("no overheidsproduct with upn"):
            response = self.client.post(
                self.path,
                self.data | {"overheidsproduct": False},
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            error = get_validation_errors(response, "uniforme_product_naam")
            self.assertEqual(error["reason"], error_reason)

        with self.subTest("overheidsproduct defaults to True"):
            response = self.client.post(self.path, self.data | {"code": "PT-3"})
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            self.assertEqual(response.data["overheidsproduct"], True)

            response = self.client.post(
                self.path, self.data | {"uniforme_product_naam": None}
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            error = get_validation_errors(response, "uniforme_product_naam")
            self.assertEqual(error["reason"], error_reason)

    def test_create_producttype_with_subtypen(self):
        data = self.data | {"subtypen": [{"naam": "spoed"}, {"naam": "regulier"}]}
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(SubType.objects.count(), 2)

    def test_create_producttype_with_duplicate_subtype_namen(self):
        data = self.data | {"subtypen": [{"naam": "spoed"}, {"naam": "Spoed"}]}
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "subtypen")
        self.assertEqual(
            error["reason"], _("Dubbele naam: {} op index {}.").format("Spoed", 1)
        )

    def test_create_producttype_with_subtype_with_uuid(self):
        uuid = uuid4()
        data = self.data | {"subtypen": [{"uuid": uuid, "naam": "spoed"}]}
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(SubType.objects.count(), 1)
        self.assertNotEqual(SubType.objects.get().uuid, uuid)

    def test_create_producttype_with_empty_subtype(self):
        data = self.data | {"subtypen": [{}]}
        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "subtypen.0.naam")
        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "required")

    def test_update_minimal_producttype(self):
        producttype = ProductTypeFactory.create()
        response = self.client.put(self.detail_path(producttype), self.data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ProductType.objects.count(), 1)

    def test_update_producttype_with_language_header(self):
        for i, header in enumerate(
            [{"Accept-Language": "en"}, {"Content-Language": "en"}]
        ):
            with self.subTest(f"{header} should set default language only"):
                producttype = ProductTypeFactory.create()
                unique_code = f"T-123-{i}"
                data = self.data | {"code": unique_code}

                response = self.client.put(
                    self.detail_path(producttype),
                    data,
                    headers=header,
                )

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data["taal"], "nl")
                self.assertEqual(response.data["naam"], self.data["naam"])
                self.assertEqual(response.headers["Content-Language"], "nl")

                producttype = ProductType.objects.get(uuid=response.data["uuid"])
                producttype.set_current_language("nl")
                self.assertEqual(producttype.naam, self.data["naam"])

    def test_update_producttype_with_thema(self):
        producttype = ProductTypeFactory.create()
        thema = ThemaFactory.create()

        data = self.data | {"thema_uuids": [thema.uuid]}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ProductType.objects.count(), 1)
        self.assertEqual(
            list(ProductType.objects.values_list("themas__naam", flat=True)),
            [thema.naam],
        )

    def test_update_producttype_removing_thema(self):
        producttype = ProductTypeFactory.create()
        data = self.data | {"thema_uuids": []}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        error = get_validation_errors(response, "thema_uuids")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "invalid")
        self.assertEqual(
            error["reason"],
            "Er is minimaal één thema vereist.",
        )

    def test_update_producttype_with_location(self):
        producttype = ProductTypeFactory.create()
        locatie = LocatieFactory.create()

        data = self.data | {"locatie_uuids": [locatie.uuid]}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ProductType.objects.count(), 1)
        self.assertEqual(
            list(ProductType.objects.values_list("locaties__naam", flat=True)),
            [locatie.naam],
        )

    def test_update_producttype_with_organisatie(self):
        producttype = ProductTypeFactory.create()
        organisatie = OrganisatieFactory.create()

        data = self.data | {"organisaties": [{"organisatie_uuid": organisatie.uuid}]}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ProductType.objects.count(), 1)
        self.assertEqual(
            list(ProductType.objects.values_list("organisaties__naam", flat=True)),
            [organisatie.naam],
        )

    def test_update_producttype_with_contact(self):
        producttype = ProductTypeFactory.create()
        contact = ContactFactory.create()

        data = self.data | {"contacten": [{"contact_uuid": contact.uuid}]}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ProductType.objects.count(), 1)
        self.assertEqual(
            list(ProductType.objects.values_list("contacten__naam", flat=True)),
            [contact.naam],
        )

    def test_update_producttype_clearing_relations(self):
        # Sending an empty list in PUT must remove the existing relation
        for field, relation, factory in (
            ("locatie_uuids", "locaties", LocatieFactory),
        ):
            with self.subTest(field=field):
                producttype = ProductTypeFactory.create()
                getattr(producttype, relation).add(factory.create())
                data = self.data | {"code": producttype.pk, field: []}

                response = self.client.put(self.detail_path(producttype), data)

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data[relation], [])
                self.assertFalse(getattr(producttype, relation).exists())

    def test_update_producttype_without_organisaties_and_contacten_clears_them(self):
        # Omitting the fields in PUT must remove the existing relations
        producttype = ProductTypeFactory.create()
        producttype.organisaties.add(OrganisatieFactory.create())
        producttype.contacten.add(ContactFactory.create())

        response = self.client.put(
            self.detail_path(producttype), self.data | {"code": producttype.pk}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["organisaties"], [])
        self.assertEqual(response.data["contacten"], [])
        self.assertFalse(producttype.organisaties.exists())
        self.assertFalse(producttype.contacten.exists())

    def test_partial_update_producttype_without_uuid_returns_error(self):
        producttype = ProductTypeFactory.create()

        data = {
            "organisaties": [{"rol": OrganisatieRolChoices.LEVERANCIER}],
            "contacten": [{"rol": ContactRolChoices.RELATIEMANAGER}],
        }
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        for name in ("organisaties.0.organisatie_uuid", "contacten.0.contact_uuid"):
            with self.subTest(name=name):
                error = get_validation_errors(response, name)
                self.assertIsNotNone(error)
                self.assertEqual(error["code"], "required")

    def test_partial_update_producttype_clearing_relations(self):
        # Sending an empty list in PATCH must remove the existing relation
        for field, relation, factory in (
            ("locatie_uuids", "locaties", LocatieFactory),
        ):
            with self.subTest(field=field):
                producttype = ProductTypeFactory.create()
                getattr(producttype, relation).add(factory.create())

                response = self.client.patch(self.detail_path(producttype), {field: []})

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data[relation], [])
                self.assertFalse(getattr(producttype, relation).exists())

    def test_patch_producttype_name_keeps_existing_relations(self):
        """
        Updating only the name must keep all existing relations, since their
        fields are omitted from the PATCH request
        """
        producttype = ProductTypeFactory.create()
        for relation, factory in (
            ("themas", ThemaFactory),
            ("locaties", LocatieFactory),
            ("organisaties", OrganisatieFactory),
            ("contacten", ContactFactory),
        ):
            getattr(producttype, relation).set([factory.create()])
        relations = {
            relation: set(getattr(producttype, relation).values_list("pk", flat=True))
            for relation in ("themas", "locaties", "organisaties", "contacten")
        }

        response = self.client.patch(self.detail_path(producttype), {"naam": "updated"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Check that each relation contains the same related record id before PATCH request
        for relation, pks in relations.items():
            with self.subTest(relation=relation):
                self.assertEqual(
                    set(getattr(producttype, relation).values_list("pk", flat=True)),
                    pks,
                )

    def test_update_producttype_with_duplicate_organisaties_and_contacten_returns_error(
        self,
    ):
        producttype = ProductTypeFactory.create()
        organisatie = OrganisatieFactory.create()
        contact = ContactFactory.create()

        data = self.data | {
            "organisaties": [
                {"organisatie_uuid": organisatie.uuid},
                {
                    "organisatie_uuid": organisatie.uuid,
                    "rol": OrganisatieRolChoices.LEVERANCIER,
                },
            ],
            "contacten": [
                {"contact_uuid": contact.uuid},
                {"contact_uuid": contact.uuid},
            ],
        }
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        organisatie_error = get_validation_errors(response, "organisaties")
        self.assertIsNotNone(organisatie_error)
        self.assertEqual(
            organisatie_error["reason"],
            _("Dubbel uuid: {} op index 1.").format(organisatie.uuid),
        )

        contact_error = get_validation_errors(response, "contacten")
        self.assertIsNotNone(contact_error)
        self.assertEqual(
            contact_error["reason"],
            _("Dubbel uuid: {} op index 1.").format(contact.uuid),
        )

    def test_update_producttype_with_invalid_rol_returns_error(self):
        producttype = ProductTypeFactory.create()
        organisatie = OrganisatieFactory.create()

        data = self.data | {
            "organisaties": [
                {"organisatie_uuid": organisatie.uuid, "rol": "relatiemanager"}
            ]
        }
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIsNotNone(get_validation_errors(response, "organisaties.0.rol"))

    def test_update_producttype_with_duplicate_uuids_returns_error(self):
        producttype = ProductTypeFactory.create()
        thema = ThemaFactory.create()
        locatie = LocatieFactory.create()

        data = self.data | {
            "thema_uuids": [thema.uuid, thema.uuid],
            "locatie_uuids": [locatie.uuid, locatie.uuid],
        }

        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        thema_error = get_validation_errors(response, "thema_uuids")
        self.assertIsNotNone(thema_error)
        self.assertEqual(thema_error["code"], "invalid")
        self.assertEqual(
            thema_error["reason"],
            _("Dubbel uuid: {} op index 1.").format(thema.uuid),
        )

        locatie_error = get_validation_errors(response, "locatie_uuids")
        self.assertIsNotNone(locatie_error)
        self.assertEqual(locatie_error["code"], "invalid")
        self.assertEqual(
            locatie_error["reason"],
            _("Dubbel uuid: {} op index 1.").format(locatie.uuid),
        )

    def test_update_producttype_with_externe_code(self):
        producttype = ProductTypeFactory.create()

        externe_codes = [{"naam": "ISO", "code": "123"}]
        data = self.data | {"externe_codes": externe_codes}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ExterneCode.objects.count(), 1)
        self.assertEqual(response.data["externe_codes"], externe_codes)

    def test_update_producttype_with_externe_code_replacing_existing(self):
        producttype = ProductTypeFactory.create()
        externe_code = ExterneCodeFactory.create(producttype=producttype)

        externe_codes = [{"naam": externe_code.naam, "code": "456"}]
        data = self.data | {"externe_codes": externe_codes}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ExterneCode.objects.count(), 1)
        self.assertEqual(response.data["externe_codes"], externe_codes)

    def test_update_producttype_removing_externe_codes(self):
        producttype = ProductTypeFactory.create()
        ExterneCodeFactory.create(producttype=producttype)
        ExterneCodeFactory.create(producttype=producttype)

        externe_codes = []
        data = self.data | {"externe_codes": externe_codes}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ExterneCode.objects.count(), 0)
        self.assertEqual(response.data["externe_codes"], externe_codes)

    def test_update_producttype_existing_externe_codes_are_kept(self):
        producttype = ProductTypeFactory.create()
        ExterneCodeFactory.create(producttype=producttype)

        response = self.client.patch(self.detail_path(producttype), self.data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ExterneCode.objects.count(), 1)

    def test_update_producttype_with_parameter(self):
        producttype = ProductTypeFactory.create()

        parameters = [{"naam": "doelgroep", "waarde": "inwoners"}]
        data = self.data | {"parameters": parameters}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Parameter.objects.count(), 1)
        self.assertEqual(response.data["parameters"], parameters)

    def test_update_producttype_with_parameter_replacing_existing(self):
        producttype = ProductTypeFactory.create()
        parameter = ParameterFactory.create(producttype=producttype)

        parameters = [{"naam": parameter.naam, "waarde": "test"}]
        data = self.data | {"parameters": parameters}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Parameter.objects.count(), 1)
        self.assertEqual(response.data["parameters"], parameters)

    def test_update_producttype_removing_parameters(self):
        producttype = ProductTypeFactory.create()
        ParameterFactory.create(producttype=producttype)
        ParameterFactory.create(producttype=producttype)

        parameters = []
        data = self.data | {"parameters": parameters}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Parameter.objects.count(), 0)
        self.assertEqual(response.data["parameters"], parameters)

    def test_update_producttype_existing_parameters_are_kept(self):
        producttype = ProductTypeFactory.create()
        ParameterFactory.create(producttype=producttype)

        response = self.client.put(self.detail_path(producttype), self.data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Parameter.objects.count(), 1)

    def test_update_producttype_with_zaaktype(self):
        producttype = ProductTypeFactory.create()

        zaaktypen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:zaaktype:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = self.data | {"zaaktypen": zaaktypen}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ZaakType.objects.count(), 1)
        self.assertEqual(
            response.data["zaaktypen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:zaaktype:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/zaaktypen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_update_producttype_with_zaaktype_replacing_existing(self):
        producttype = ProductTypeFactory.create()
        ZaakTypeFactory.create(producttype=producttype)

        zaaktypen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:zaaktype:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = self.data | {"zaaktypen": zaaktypen}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ZaakType.objects.count(), 1)
        self.assertEqual(
            response.data["zaaktypen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:zaaktype:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/zaaktypen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_update_producttype_removing_zaaktypen(self):
        producttype = ProductTypeFactory.create()
        ZaakTypeFactory.create(producttype=producttype)
        ZaakTypeFactory.create(producttype=producttype)

        zaaktypen = []
        data = self.data | {"zaaktypen": zaaktypen}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ZaakType.objects.count(), 0)
        self.assertEqual(response.data["zaaktypen"], zaaktypen)

    def test_update_producttype_existing_zaaktypen_are_kept(self):
        producttype = ProductTypeFactory.create()
        ZaakTypeFactory.create(producttype=producttype)

        response = self.client.put(self.detail_path(producttype), self.data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ZaakType.objects.count(), 1)

    def test_update_producttype_with_verzoektype(self):
        producttype = ProductTypeFactory.create()

        verzoektypen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:verzoektype:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = self.data | {"verzoektypen": verzoektypen}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(VerzoekType.objects.count(), 1)
        self.assertEqual(
            response.data["verzoektypen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:verzoektype:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/verzoektypen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_update_producttype_with_verzoektype_replacing_existing(self):
        producttype = ProductTypeFactory.create()
        VerzoekTypeFactory.create(producttype=producttype)

        verzoektypen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:verzoektype:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = self.data | {"verzoektypen": verzoektypen}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(VerzoekType.objects.count(), 1)
        self.assertEqual(
            response.data["verzoektypen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:verzoektype:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/verzoektypen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_update_producttype_removing_verzoektypen(self):
        producttype = ProductTypeFactory.create()
        VerzoekTypeFactory.create(producttype=producttype)
        VerzoekTypeFactory.create(producttype=producttype)

        verzoektypen = []
        data = self.data | {"verzoektypen": verzoektypen}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(VerzoekType.objects.count(), 0)
        self.assertEqual(response.data["verzoektypen"], verzoektypen)

    def test_update_producttype_existing_verzoektypen_are_kept(self):
        producttype = ProductTypeFactory.create()
        VerzoekTypeFactory.create(producttype=producttype)

        response = self.client.put(self.detail_path(producttype), self.data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(VerzoekType.objects.count(), 1)

    def test_update_producttype_with_proces(self):
        producttype = ProductTypeFactory.create()

        processen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:proces:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = self.data | {"processen": processen}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Proces.objects.count(), 1)
        self.assertEqual(
            response.data["processen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:proces:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/processen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_update_producttype_with_proces_replacing_existing(self):
        producttype = ProductTypeFactory.create()
        ProcesFactory.create(producttype=producttype)

        processen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:proces:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = self.data | {"processen": processen}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Proces.objects.count(), 1)
        self.assertEqual(
            response.data["processen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:proces:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/processen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_update_producttype_removing_processen(self):
        producttype = ProductTypeFactory.create()
        ProcesFactory.create(producttype=producttype)
        ProcesFactory.create(producttype=producttype)

        processen = []
        data = self.data | {"processen": processen}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Proces.objects.count(), 0)
        self.assertEqual(response.data["processen"], processen)

    def test_update_producttype_existing_processen_are_kept(self):
        producttype = ProductTypeFactory.create()
        ProcesFactory.create(producttype=producttype)

        response = self.client.put(self.detail_path(producttype), self.data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Proces.objects.count(), 1)

    def test_update_producttype_removing_subtypen(self):
        producttype = ProductTypeFactory.create()
        SubTypeFactory.create(producttype=producttype)
        SubTypeFactory.create(producttype=producttype)

        with self.subTest("PUT"):
            response = self.client.put(
                self.detail_path(producttype), self.data | {"subtypen": []}
            )

            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(SubType.objects.count(), 0)
            self.assertEqual(response.data["subtypen"], [])

        SubTypeFactory.create(producttype=producttype)

        with self.subTest("PATCH"):
            response = self.client.patch(
                self.detail_path(producttype), {"subtypen": []}
            )

            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(SubType.objects.count(), 0)
            self.assertEqual(response.data["subtypen"], [])

    def test_update_producttype_removing_subtype_used_in_product(self):
        producttype = ProductTypeFactory.create()
        subtype = SubTypeFactory.create(producttype=producttype)
        ProductFactory.create(producttype=producttype, subtype=subtype)

        response = self.client.patch(self.detail_path(producttype), {"subtypen": []})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "subtypen")
        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "invalid")
        self.assertEqual(
            error["reason"],
            _(
                "Een subtype kan niet worden verwijderd omdat er gerelateerde producten zijn."
            ),
        )
        self.assertEqual(producttype.subtypen.count(), 1)

    def test_update_producttype_updating_and_removing_subtypen(self):
        producttype = ProductTypeFactory.create()
        subtype_to_be_updated = SubTypeFactory.create(
            producttype=producttype, naam="spoed"
        )
        SubTypeFactory.create(producttype=producttype, naam="regulier")

        data = {
            "subtypen": [
                {
                    "uuid": subtype_to_be_updated.uuid,
                    "naam": "urgent",
                }
            ]
        }

        expected_data = [
            {
                "uuid": str(subtype_to_be_updated.uuid),
                "naam": "urgent",
            }
        ]

        with self.subTest("PUT"):
            response = self.client.put(self.detail_path(producttype), self.data | data)

            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(SubType.objects.count(), 1)
            self.assertEqual(response.data["subtypen"], expected_data)

        with self.subTest("PATCH"):
            response = self.client.patch(self.detail_path(producttype), data)

            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(SubType.objects.count(), 1)
            self.assertEqual(response.data["subtypen"], expected_data)

    def test_update_producttype_creating_and_removing_subtypen(self):
        data = {"subtypen": [{"naam": "urgent"}]}

        with self.subTest("PUT"):
            producttype = ProductTypeFactory.create()
            SubTypeFactory.create(producttype=producttype, naam="spoed")

            response = self.client.put(self.detail_path(producttype), self.data | data)

            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(producttype.subtypen.count(), 1)
            self.assertEqual(producttype.subtypen.get().naam, "urgent")

        with self.subTest("PATCH"):
            producttype = ProductTypeFactory.create()
            SubTypeFactory.create(producttype=producttype, naam="spoed")

            response = self.client.patch(self.detail_path(producttype), data)

            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(producttype.subtypen.count(), 1)
            self.assertEqual(producttype.subtypen.get().naam, "urgent")

    def test_update_producttype_replacing_subtype_with_same_naam(self):
        producttype = ProductTypeFactory.create()
        subtype = SubTypeFactory.create(producttype=producttype, naam="spoed")

        response = self.client.patch(
            self.detail_path(producttype),
            {"subtypen": [{"naam": "spoed"}]},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(producttype.subtypen.count(), 1)
        self.assertNotEqual(producttype.subtypen.get().uuid, subtype.uuid)

    def test_update_producttype_swapping_subtype_namen(self):
        producttype = ProductTypeFactory.create()
        spoed = SubTypeFactory.create(producttype=producttype, naam="spoed")
        regulier = SubTypeFactory.create(producttype=producttype, naam="regulier")

        response = self.client.patch(
            self.detail_path(producttype),
            {
                "subtypen": [
                    {"uuid": spoed.uuid, "naam": "regulier"},
                    {"uuid": regulier.uuid, "naam": "spoed"},
                ]
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        spoed.refresh_from_db()
        regulier.refresh_from_db()
        self.assertEqual(spoed.naam, "regulier")
        self.assertEqual(regulier.naam, "spoed")

    def test_update_producttype_creating_subtype_with_naam_of_renamed_subtype(self):
        producttype = ProductTypeFactory.create()
        subtype = SubTypeFactory.create(producttype=producttype, naam="spoed")

        response = self.client.patch(
            self.detail_path(producttype),
            {
                "subtypen": [
                    {"naam": "spoed"},
                    {"uuid": subtype.uuid, "naam": "urgent"},
                ]
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        subtype.refresh_from_db()
        self.assertEqual(subtype.naam, "urgent")
        self.assertEqual(
            set(producttype.subtypen.values_list("naam", flat=True)),
            {"spoed", "urgent"},
        )

    def test_partial_update_producttype_keeping_subtype_naam(self):
        producttype = ProductTypeFactory.create()
        subtype = SubTypeFactory.create(producttype=producttype, naam="spoed")

        response = self.client.patch(
            self.detail_path(producttype),
            {"subtypen": [{"uuid": subtype.uuid}, {"naam": "urgent"}]},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        subtype.refresh_from_db()
        self.assertEqual(subtype.naam, "spoed")
        self.assertEqual(producttype.subtypen.count(), 2)

    def test_partial_update_producttype_with_new_subtype_without_naam(self):
        producttype = ProductTypeFactory.create()

        response = self.client.patch(
            self.detail_path(producttype), {"subtypen": [{"naam": "spoed"}, {}]}
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "subtypen.1.naam")
        self.assertEqual(error["code"], "required")
        self.assertFalse(SubType.objects.exists())

    def test_partial_update_producttype_with_naam_of_subtype_without_naam(self):
        producttype = ProductTypeFactory.create()
        spoed = SubTypeFactory.create(producttype=producttype, naam="spoed")
        regulier = SubTypeFactory.create(producttype=producttype, naam="regulier")

        response = self.client.patch(
            self.detail_path(producttype),
            {
                "subtypen": [
                    {"uuid": spoed.uuid},
                    {"uuid": regulier.uuid, "naam": "spoed"},
                ]
            },
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "subtypen")
        self.assertEqual(
            error["reason"], _("Dubbele naam: {} op index {}.").format("spoed", 1)
        )
        regulier.refresh_from_db()
        self.assertEqual(regulier.naam, "regulier")

    def test_update_producttype_with_duplicate_subtype_namen(self):
        producttype = ProductTypeFactory.create()

        response = self.client.patch(
            self.detail_path(producttype),
            {"subtypen": [{"naam": "spoed"}, {"naam": "spoed"}]},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "subtypen")
        self.assertEqual(
            error["reason"], _("Dubbele naam: {} op index {}.").format("spoed", 1)
        )
        self.assertFalse(SubType.objects.exists())

    def test_update_producttype_with_subtype_not_part_of_producttype(self):
        producttype = ProductTypeFactory.create()
        subtype_of_other_producttype = SubTypeFactory.create()

        data = {
            "subtypen": [{"uuid": subtype_of_other_producttype.uuid, "naam": "spoed"}]
        }

        expected_reason = _(
            "Producttype subtype uuid {} op index 0 is niet onderdeel van het Producttype object."
        ).format(subtype_of_other_producttype.uuid)

        with self.subTest("PUT"):
            response = self.client.put(self.detail_path(producttype), self.data | data)

            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

            error = get_validation_errors(response, "subtypen")
            self.assertIsNotNone(error)
            self.assertEqual(error["code"], "invalid")
            self.assertEqual(error["reason"], expected_reason)

        with self.subTest("PATCH"):
            response = self.client.patch(self.detail_path(producttype), data)

            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

            error = get_validation_errors(response, "subtypen")
            self.assertIsNotNone(error)
            self.assertEqual(error["code"], "invalid")
            self.assertEqual(error["reason"], expected_reason)

    def test_update_producttype_with_subtype_uuid_not_existing(self):
        producttype = ProductTypeFactory.create()

        subtype_uuid = uuid4()

        data = {"subtypen": [{"uuid": subtype_uuid, "naam": "spoed"}]}

        expected_reason = _(
            "Producttype subtype uuid {} op index 0 bestaat niet."
        ).format(subtype_uuid)

        with self.subTest("PUT"):
            response = self.client.put(self.detail_path(producttype), self.data | data)

            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

            error = get_validation_errors(response, "subtypen")
            self.assertIsNotNone(error)
            self.assertEqual(error["code"], "invalid")
            self.assertEqual(error["reason"], expected_reason)

        with self.subTest("PATCH"):
            response = self.client.patch(self.detail_path(producttype), data)

            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

            error = get_validation_errors(response, "subtypen")
            self.assertIsNotNone(error)
            self.assertEqual(error["code"], "invalid")
            self.assertEqual(error["reason"], expected_reason)

    def test_update_producttype_with_duplicate_subtypen_uuids(self):
        producttype = ProductTypeFactory.create()
        subtype_to_be_updated = SubTypeFactory.create(producttype=producttype)

        expected_reason = _("Dubbel uuid: {} op index 1.").format(
            subtype_to_be_updated.uuid
        )

        data = {
            "subtypen": [
                {"uuid": subtype_to_be_updated.uuid, "naam": "spoed"},
                {"uuid": subtype_to_be_updated.uuid, "naam": "regulier"},
            ]
        }

        with self.subTest("PUT"):
            response = self.client.put(self.detail_path(producttype), self.data | data)

            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

            error = get_validation_errors(response, "subtypen")
            self.assertIsNotNone(error)
            self.assertEqual(error["code"], "invalid")
            self.assertEqual(error["reason"], expected_reason)

        with self.subTest("PATCH"):
            response = self.client.patch(self.detail_path(producttype), data)

            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

            error = get_validation_errors(response, "subtypen")
            self.assertIsNotNone(error)
            self.assertEqual(error["code"], "invalid")
            self.assertEqual(error["reason"], expected_reason)

    def test_update_producttype_creates_log_and_history(self):
        producttype = ProductTypeFactory.create()

        data = self.data | {"naam": "test123"}
        response = self.client.put(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ProductType.objects.count(), 1)

        log = TimelineLogProxy.objects.filter(
            content_type__exact=ContentType.objects.get_for_model(producttype).pk,
            object_id=producttype.pk,
        ).get()

        self.assertEqual(log.event, Events.update)
        # version is not created with factoryboy
        self.assertEqual(Version.objects.get_for_object(producttype).count(), 1)

    def test_partial_update_producttype(self):
        producttype = ProductTypeFactory.create()
        locatie = LocatieFactory.create()

        producttype.locaties.add(locatie)
        producttype.save()

        data = {"naam": "update"}

        response = self.client.patch(self.detail_path(producttype), data)
        producttype.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(producttype.locaties.count(), 1)
        self.assertEqual(producttype.naam, "update")

    def test_partial_update_producttype_with_duplicate_uuids_returns_error(self):
        producttype = ProductTypeFactory.create()
        thema = ThemaFactory.create()

        data = {
            "thema_uuids": [thema.uuid, thema.uuid],
        }

        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "thema_uuids")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "invalid")
        self.assertEqual(
            error["reason"],
            _("Dubbel uuid: {} op index 1.").format(thema.uuid),
        )

    def test_partial_update_producttype_replacing_organisaties(self):
        producttype = ProductTypeFactory.create()
        old_organisatie = OrganisatieFactory.create()
        producttype.organisaties.add(old_organisatie)
        organisatie = OrganisatieFactory.create()

        data = {
            "organisaties": [
                {
                    "organisatie_uuid": organisatie.uuid,
                }
            ]
        }
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            list(ProductTypeOrganisatie.objects.values_list("organisatie", "rol")),
            [(organisatie.id, "")],
        )

    def test_partial_update_producttype_existing_organisaties_are_kept(self):
        producttype = ProductTypeFactory.create()
        organisatie = OrganisatieFactory.create()
        producttype.organisaties.add(
            organisatie, through_defaults={"rol": OrganisatieRolChoices.LEVERANCIER}
        )

        response = self.client.patch(self.detail_path(producttype), {"naam": "abc"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            list(ProductTypeOrganisatie.objects.values_list("organisatie", "rol")),
            [(organisatie.id, OrganisatieRolChoices.LEVERANCIER)],
        )

    def test_partial_update_producttype_removing_thema(self):
        producttype = ProductTypeFactory.create()
        data = {"thema_uuids": []}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        error = get_validation_errors(response, "thema_uuids")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "invalid")
        self.assertEqual(error["reason"], _("Er is minimaal één thema vereist."))

    def test_partial_update_producttype_with_externe_code(self):
        producttype = ProductTypeFactory.create()

        externe_codes = [{"naam": "ISO", "code": "123"}]
        data = {"externe_codes": externe_codes}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ExterneCode.objects.count(), 1)
        self.assertEqual(response.data["externe_codes"], externe_codes)

    def test_partial_update_producttype_with_externe_code_replacing_existing(self):
        producttype = ProductTypeFactory.create()
        externe_code = ExterneCodeFactory.create(producttype=producttype)

        externe_codes = [{"naam": externe_code.naam, "code": "456"}]
        data = {"externe_codes": externe_codes}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ExterneCode.objects.count(), 1)
        self.assertEqual(response.data["externe_codes"], externe_codes)

    def test_partial_update_producttype_removing_externe_codes(self):
        producttype = ProductTypeFactory.create()
        ExterneCodeFactory.create(producttype=producttype)
        ExterneCodeFactory.create(producttype=producttype)

        externe_codes = []
        data = {"externe_codes": externe_codes}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ExterneCode.objects.count(), 0)
        self.assertEqual(response.data["externe_codes"], externe_codes)

    def test_partial_update_producttype_existing_externe_codes_are_kept(self):
        producttype = ProductTypeFactory.create()
        ExterneCodeFactory.create(producttype=producttype)

        response = self.client.patch(self.detail_path(producttype), {"naam": "test"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ExterneCode.objects.count(), 1)

    def test_partial_update_producttype_with_nested_object_without_required_fields(
        self,
    ):
        producttype = ProductTypeFactory.create()

        for field, required in (
            ("parameters", ("naam", "waarde")),
            ("externe_codes", ("naam", "code")),
        ):
            with self.subTest(field):
                response = self.client.patch(
                    self.detail_path(producttype), {field: [{}]}
                )

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                for name in required:
                    error = get_validation_errors(response, f"{field}.0.{name}")
                    self.assertEqual(error["code"], "required")

    def test_partial_update_producttype_with_parameter(self):
        producttype = ProductTypeFactory.create()

        parameters = [{"naam": "doelgroep", "waarde": "inwoners"}]
        data = {"parameters": parameters}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Parameter.objects.count(), 1)
        self.assertEqual(response.data["parameters"], parameters)

    def test_partial_update_producttype_with_parameter_replacing_existing(self):
        producttype = ProductTypeFactory.create()
        parameter = ParameterFactory.create(producttype=producttype)

        parameters = [{"naam": parameter.naam, "waarde": "test"}]
        data = {"parameters": parameters}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Parameter.objects.count(), 1)
        self.assertEqual(response.data["parameters"], parameters)

    def test_partial_update_producttype_removing_parameters(self):
        producttype = ProductTypeFactory.create()
        ParameterFactory.create(producttype=producttype)
        ParameterFactory.create(producttype=producttype)

        parameters = []
        data = {"parameters": parameters}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Parameter.objects.count(), 0)
        self.assertEqual(response.data["parameters"], parameters)

    def test_partial_update_producttype_existing_parameters_are_kept(self):
        producttype = ProductTypeFactory.create()
        ParameterFactory.create(producttype=producttype)

        response = self.client.patch(self.detail_path(producttype), {"naam": "test"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Parameter.objects.count(), 1)

    def test_partial_update_producttype_with_zaaktype(self):
        producttype = ProductTypeFactory.create()

        zaaktypen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:zaaktype:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = {"zaaktypen": zaaktypen}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ZaakType.objects.count(), 1)
        self.assertEqual(
            response.data["zaaktypen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:zaaktype:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/zaaktypen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_partial_update_producttype_with_zaaktype_replacing_existing(self):
        producttype = ProductTypeFactory.create()
        ZaakTypeFactory.create(producttype=producttype)

        zaaktypen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:zaaktype:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = {"zaaktypen": zaaktypen}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ZaakType.objects.count(), 1)
        self.assertEqual(
            response.data["zaaktypen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:zaaktype:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/zaaktypen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_partial_update_producttype_removing_zaaktypen(self):
        producttype = ProductTypeFactory.create()
        ZaakTypeFactory.create(producttype=producttype)
        ZaakTypeFactory.create(producttype=producttype)

        zaaktypen = []
        data = {"zaaktypen": zaaktypen}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ZaakType.objects.count(), 0)
        self.assertEqual(response.data["zaaktypen"], zaaktypen)

    def test_partial_update_producttype_existing_zaaktypen_are_kept(self):
        producttype = ProductTypeFactory.create()
        ZaakTypeFactory.create(producttype=producttype)

        response = self.client.patch(self.detail_path(producttype), {"naam": "test"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ZaakType.objects.count(), 1)

    def test_partial_update_producttype_with_verzoektype(self):
        producttype = ProductTypeFactory.create()

        verzoektypen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:verzoektype:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = {"verzoektypen": verzoektypen}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(VerzoekType.objects.count(), 1)
        self.assertEqual(
            response.data["verzoektypen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:verzoektype:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/verzoektypen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_partial_update_producttype_with_verzoektype_replacing_existing(self):
        producttype = ProductTypeFactory.create()
        VerzoekTypeFactory.create(producttype=producttype)

        verzoektypen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:verzoektype:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = {"verzoektypen": verzoektypen}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(VerzoekType.objects.count(), 1)
        self.assertEqual(
            response.data["verzoektypen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:verzoektype:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/verzoektypen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_partial_update_producttype_removing_verzoektypen(self):
        producttype = ProductTypeFactory.create()
        VerzoekTypeFactory.create(producttype=producttype)
        VerzoekTypeFactory.create(producttype=producttype)

        verzoektypen = []
        data = {"verzoektypen": verzoektypen}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(VerzoekType.objects.count(), 0)
        self.assertEqual(response.data["verzoektypen"], verzoektypen)

    def test_partial_update_producttype_existing_verzoektypen_are_kept(self):
        producttype = ProductTypeFactory.create()
        VerzoekTypeFactory.create(producttype=producttype)

        response = self.client.patch(self.detail_path(producttype), {"naam": "test"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(VerzoekType.objects.count(), 1)

    def test_partial_update_producttype_with_proces(self):
        producttype = ProductTypeFactory.create()

        processen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:proces:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = {"processen": processen}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Proces.objects.count(), 1)
        self.assertEqual(
            response.data["processen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:proces:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/processen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_partial_update_producttype_with_proces_replacing_existing(self):
        producttype = ProductTypeFactory.create()
        ProcesFactory.create(producttype=producttype)

        processen = [
            {
                "urn": "urn:nld:maykin:openzaak:ztc:proces:uuid:99a8bd4f-4144-4105-9850-e477628852fc"
            }
        ]
        data = {"processen": processen}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Proces.objects.count(), 1)
        self.assertEqual(
            response.data["processen"],
            [
                {
                    "urn": "urn:nld:maykin:openzaak:ztc:proces:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
                    "url": "https://gemeente-a.zgw.nl/processen/99a8bd4f-4144-4105-9850-e477628852fc",
                }
            ],
        )

    def test_partial_update_producttype_removing_processen(self):
        producttype = ProductTypeFactory.create()
        ProcesFactory.create(producttype=producttype)
        ProcesFactory.create(producttype=producttype)

        processen = []
        data = {"processen": processen}
        response = self.client.patch(self.detail_path(producttype), data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Proces.objects.count(), 0)
        self.assertEqual(response.data["processen"], processen)

    def test_partial_update_producttype_existing_processen_are_kept(self):
        producttype = ProductTypeFactory.create()
        ProcesFactory.create(producttype=producttype)

        response = self.client.patch(self.detail_path(producttype), {"naam": "test"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Proces.objects.count(), 1)

    def test_read_producttype_link(self):
        producttype = ProductTypeFactory.create()
        link = LinkFactory.create(producttype=producttype)

        response = self.client.get(self.detail_path(producttype))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected_data = [
            {
                "uuid": str(link.uuid),
                "naam": link.naam,
                "url": link.url,
            }
        ]

        self.assertEqual(response.data["links"], expected_data)

    def test_read_producttype_bestand(self):
        producttype = ProductTypeFactory.create()
        bestand = BestandFactory.create(producttype=producttype)

        response = self.client.get(self.detail_path(producttype))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected_data = [
            {
                "uuid": str(bestand.uuid),
                "bestand": "http://testserver" + bestand.bestand.url,
            }
        ]
        self.assertEqual(response.data["bestanden"], expected_data)

    def test_read_producttype_prijs(self):
        producttype = ProductTypeFactory.create()
        prijs = PrijsFactory.create(producttype=producttype)
        prijs_optie = PrijsOptieFactory.create(prijs=prijs)

        response = self.client.get(self.detail_path(producttype))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected_data = [
            {
                "uuid": str(prijs.uuid),
                "actief_vanaf": str(prijs.actief_vanaf),
                "prijsopties": [
                    {
                        "uuid": str(prijs_optie.uuid),
                        "bedrag": str(prijs_optie.bedrag),
                        "beschrijving": prijs_optie.beschrijving,
                    }
                ],
                "prijsregels": [],
            }
        ]
        self.assertEqual(response.data["prijzen"], expected_data)

    def test_read_producttypen(self):
        producttype1 = ProductTypeFactory.create(
            publicatie_start_datum=date(2024, 1, 1)
        )
        producttype1.themas.add(self.thema)
        producttype1.save()

        producttype2 = ProductTypeFactory.create(
            publicatie_start_datum=date(2024, 1, 1)
        )
        producttype2.themas.add(self.thema)
        producttype2.save()

        response = self.client.get(self.path)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        expected_data = [
            {
                "uuid": str(producttype1.uuid),
                "naam": producttype1.naam,
                "code": producttype1.code,
                "samenvatting": producttype1.samenvatting,
                "interne_opmerkingen": producttype1.interne_opmerkingen,
                "taal": "nl",
                "uniforme_product_naam": producttype1.uniforme_product_naam.naam,
                "overheidsproduct": True,
                "subtypen": [],
                "doelgroep": "burgers",
                "toegestane_statussen": [],
                "verbruiksobject_schema": None,
                "dataobject_schema": None,
                "prijzen": [],
                "links": [],
                "acties": [],
                "bestanden": [],
                "locaties": [],
                "organisaties": [],
                "eigenaar": None,
                "contacten": [],
                "externe_codes": [],
                "parameters": [],
                "zaaktypen": [],
                "verzoektypen": [],
                "processen": [],
                "gepubliceerd": True,
                "publicatie_start_datum": "2024-01-01",
                "publicatie_eind_datum": None,
                "aanmaak_datum": producttype1.aanmaak_datum.astimezone().isoformat(),
                "update_datum": producttype1.update_datum.astimezone().isoformat(),
                "keywords": [],
                "facetwaarden": [],
                "themas": [
                    {
                        "uuid": str(self.thema.uuid),
                        "naam": self.thema.naam,
                        "gepubliceerd": True,
                        "aanmaak_datum": self.thema.aanmaak_datum.astimezone().isoformat(),
                        "update_datum": self.thema.update_datum.astimezone().isoformat(),
                        "beschrijving": self.thema.beschrijving,
                        "hoofd_thema": self.thema.hoofd_thema,
                    }
                ],
            },
            {
                "uuid": str(producttype2.uuid),
                "naam": producttype2.naam,
                "code": producttype2.code,
                "samenvatting": producttype2.samenvatting,
                "interne_opmerkingen": producttype2.interne_opmerkingen,
                "taal": "nl",
                "uniforme_product_naam": producttype2.uniforme_product_naam.naam,
                "overheidsproduct": True,
                "subtypen": [],
                "doelgroep": "burgers",
                "toegestane_statussen": [],
                "verbruiksobject_schema": None,
                "dataobject_schema": None,
                "prijzen": [],
                "links": [],
                "acties": [],
                "bestanden": [],
                "locaties": [],
                "organisaties": [],
                "eigenaar": None,
                "contacten": [],
                "externe_codes": [],
                "parameters": [],
                "zaaktypen": [],
                "verzoektypen": [],
                "processen": [],
                "gepubliceerd": True,
                "publicatie_start_datum": "2024-01-01",
                "publicatie_eind_datum": None,
                "aanmaak_datum": producttype2.aanmaak_datum.astimezone().isoformat(),
                "update_datum": producttype2.update_datum.astimezone().isoformat(),
                "keywords": [],
                "facetwaarden": [],
                "themas": [
                    {
                        "uuid": str(self.thema.uuid),
                        "naam": self.thema.naam,
                        "gepubliceerd": True,
                        "aanmaak_datum": self.thema.aanmaak_datum.astimezone().isoformat(),
                        "update_datum": self.thema.update_datum.astimezone().isoformat(),
                        "beschrijving": self.thema.beschrijving,
                        "hoofd_thema": self.thema.hoofd_thema,
                    }
                ],
            },
        ]
        self.assertCountEqual(response.data["results"], expected_data)

    def test_read_producttype(self):
        producttype = ProductTypeFactory.create(publicatie_start_datum=date(2024, 1, 1))
        producttype.themas.add(self.thema)
        producttype.save()

        response = self.client.get(self.detail_path(producttype))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected_data = {
            "uuid": str(producttype.uuid),
            "naam": producttype.naam,
            "code": producttype.code,
            "samenvatting": producttype.samenvatting,
            "interne_opmerkingen": producttype.interne_opmerkingen,
            "taal": "nl",
            "uniforme_product_naam": producttype.uniforme_product_naam.naam,
            "overheidsproduct": True,
            "subtypen": [],
            "doelgroep": "burgers",
            "toegestane_statussen": [],
            "verbruiksobject_schema": None,
            "dataobject_schema": None,
            "prijzen": [],
            "links": [],
            "acties": [],
            "bestanden": [],
            "gepubliceerd": True,
            "publicatie_start_datum": "2024-01-01",
            "publicatie_eind_datum": None,
            "aanmaak_datum": producttype.aanmaak_datum.astimezone().isoformat(),
            "update_datum": producttype.update_datum.astimezone().isoformat(),
            "keywords": [],
            "locaties": [],
            "organisaties": [],
            "eigenaar": None,
            "contacten": [],
            "externe_codes": [],
            "parameters": [],
            "zaaktypen": [],
            "verzoektypen": [],
            "processen": [],
            "facetwaarden": [],
            "themas": [
                {
                    "uuid": str(self.thema.uuid),
                    "naam": self.thema.naam,
                    "gepubliceerd": True,
                    "aanmaak_datum": self.thema.aanmaak_datum.astimezone().isoformat(),
                    "update_datum": self.thema.update_datum.astimezone().isoformat(),
                    "beschrijving": self.thema.beschrijving,
                    "hoofd_thema": self.thema.hoofd_thema,
                }
            ],
        }

        self.assertEqual(response.data, expected_data)

    def test_read_producttype_in_other_language(self):
        producttype = ProductTypeFactory.create()
        producttype.themas.add(self.thema)
        producttype.set_current_language("en")
        producttype.naam = "producttype EN"
        producttype.samenvatting = "summary"
        producttype.save()

        response = self.client.get(
            self.detail_path(producttype), headers={"Accept-Language": "en"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["naam"], "producttype EN")
        self.assertEqual(response.data["samenvatting"], "summary")
        self.assertEqual(response.data["taal"], "en")

    def test_read_producttype_in_fallback_language(self):
        producttype = ProductTypeFactory.create(
            naam="producttype NL", samenvatting="samenvatting"
        )
        producttype.themas.add(self.thema)
        producttype.save()

        response = self.client.get(
            self.detail_path(producttype), headers={"Accept-Language": "de"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["naam"], "producttype NL")
        self.assertEqual(response.data["samenvatting"], "samenvatting")
        self.assertEqual(response.data["taal"], "nl")

    def test_delete_producttype(self):
        producttype = ProductTypeFactory.create()

        LinkFactory.create(producttype=producttype)

        response = self.client.delete(self.detail_path(producttype))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(ProductType.objects.count(), 0)
        self.assertEqual(Link.objects.count(), 0)

    def test_delete_producttype_creates_log(self):
        producttype = ProductTypeFactory.create()
        response = self.client.delete(self.detail_path(producttype))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(ProductType.objects.count(), 0)

        log = TimelineLogProxy.objects.filter(
            content_type__exact=ContentType.objects.get_for_model(producttype).pk,
            object_id=producttype.pk,
        ).get()

        self.assertEqual(log.event, Events.delete)

    def test_delete_producttype_with_product(self):
        producttype = ProductTypeFactory.create()
        ProductFactory.create(producttype=producttype)

        response = self.client.delete(self.detail_path(producttype))

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "producten")
        self.assertEqual(error["code"], "invalid")
        self.assertEqual(
            error["reason"],
            _(
                "Dit producttype kan niet worden verwijderd omdat er gerelateerde producten zijn."
            ),
        )
        self.assertEqual(ProductType.objects.count(), 1)
        self.assertFalse(
            TimelineLogProxy.objects.filter(
                content_type__exact=ContentType.objects.get_for_model(producttype).pk,
                object_id=producttype.pk,
            ).exists()
        )

    def test_delete_producttype_with_product_with_subtype(self):
        producttype = ProductTypeFactory.create()
        subtype = SubTypeFactory.create(producttype=producttype)
        ProductFactory.create(producttype=producttype, subtype=subtype)

        response = self.client.delete(self.detail_path(producttype))

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ProductType.objects.count(), 1)
        self.assertEqual(SubType.objects.count(), 1)


@freeze_time("2024-01-01")
class TestProductTypeActions(BaseApiTestCase):
    is_superuser = True

    def setUp(self):
        super().setUp()
        self.producttype = ProductTypeFactory.create()
        self.list_path = reverse("producttype-actuele-prijzen")
        self.detail_path = reverse(
            "producttype-actuele-prijs", args=(self.producttype.uuid,)
        )

        self.expected_data = {
            "uuid": str(self.producttype.uuid),
            "code": self.producttype.code,
            "upl_naam": self.producttype.uniforme_product_naam.naam,
            "upl_uri": self.producttype.uniforme_product_naam.uri,
            "actuele_prijs": None,
        }

    def test_get_actuele_prijzen_when_producttype_has_no_prijzen(self):
        response = self.client.get(self.list_path)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            [
                self.expected_data,
            ],
        )

    def test_get_actuele_prijs_when_producttype_has_no_prijzen(self):
        response = self.client.get(self.detail_path)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            self.expected_data,
        )

    def test_get_actuele_prijzen_when_producttype_only_has_prijs_in_future(self):
        PrijsFactory.create(
            producttype=self.producttype, actief_vanaf=datetime.date(2024, 2, 2)
        )

        response = self.client.get(self.list_path)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            [
                self.expected_data,
            ],
        )

    def test_get_actuele_prijzen_when_producttype_has_prijsregels(self):
        prijs = PrijsFactory.create(
            producttype=self.producttype,
            actief_vanaf=datetime.date(2024, 1, 1),
        )

        optie = PrijsOptieFactory.create(prijs=prijs)

        response = self.client.get(self.list_path)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            [
                self.expected_data
                | {
                    "actuele_prijs": {
                        "uuid": str(prijs.uuid),
                        "actief_vanaf": "2024-01-01",
                        "prijsopties": [
                            {
                                "bedrag": str(optie.bedrag),
                                "beschrijving": optie.beschrijving,
                                "uuid": str(optie.uuid),
                            }
                        ],
                        "prijsregels": [],
                    },
                },
            ],
        )

    def test_get_actuele_prijzen_when_producttype_has_actuele_prijs(self):
        prijs = PrijsFactory.create(
            producttype=self.producttype,
            actief_vanaf=datetime.date(2024, 1, 1),
        )

        regel = PrijsRegelFactory.create(prijs=prijs)

        response = self.client.get(self.list_path)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            [
                self.expected_data
                | {
                    "actuele_prijs": {
                        "uuid": str(prijs.uuid),
                        "actief_vanaf": "2024-01-01",
                        "prijsregels": [
                            {
                                "url": regel.url,
                                "beschrijving": regel.beschrijving,
                                "uuid": str(regel.uuid),
                                "mapping": regel.mapping,
                            }
                        ],
                        "prijsopties": [],
                    },
                },
            ],
        )

    def test_get_actuele_prijs_when_producttype_has_prijsopties(self):
        prijs = PrijsFactory.create(
            producttype=self.producttype,
            actief_vanaf=datetime.date(2024, 1, 1),
        )

        optie = PrijsOptieFactory.create(prijs=prijs)

        response = self.client.get(self.detail_path)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            self.expected_data
            | {
                "actuele_prijs": {
                    "uuid": str(prijs.uuid),
                    "actief_vanaf": "2024-01-01",
                    "prijsopties": [
                        {
                            "bedrag": str(optie.bedrag),
                            "beschrijving": optie.beschrijving,
                            "uuid": str(optie.uuid),
                        }
                    ],
                    "prijsregels": [],
                },
            },
        )

    def test_get_actuele_prijs_when_producttype_has_prijsregels(self):
        prijs = PrijsFactory.create(
            producttype=self.producttype,
            actief_vanaf=datetime.date(2024, 1, 1),
        )

        regel = PrijsRegelFactory.create(prijs=prijs)

        response = self.client.get(self.detail_path)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            self.expected_data
            | {
                "actuele_prijs": {
                    "uuid": str(prijs.uuid),
                    "actief_vanaf": "2024-01-01",
                    "prijsregels": [
                        {
                            "url": regel.url,
                            "beschrijving": regel.beschrijving,
                            "uuid": str(regel.uuid),
                            "mapping": regel.mapping,
                        }
                    ],
                    "prijsopties": [],
                },
            },
        )

    def test_put_vertaling(self):
        path = reverse("producttype-vertaling", args=(self.producttype.uuid, "en"))

        data = {"naam": "name EN", "samenvatting": "summary EN"}
        response = self.client.put(path, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {
                "uuid": str(self.producttype.uuid),
                "naam": "name EN",
                "samenvatting": "summary EN",
            },
        )
        self.producttype.set_current_language("en")
        self.assertEqual(self.producttype.naam, "name EN")

        self.producttype.set_current_language("nl")
        self.assertNotEqual(self.producttype.naam, "name EN")

    def test_put_nl_vertaling(self):
        path = reverse("producttype-vertaling", args=(self.producttype.uuid, "nl"))

        data = {"naam": "name NL", "samenvatting": "summary NL"}
        response = self.client.put(path, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_put_vertaling_with_unsupported_language(self):
        path = reverse("producttype-vertaling", args=(self.producttype.uuid, "fr"))

        data = {"naam": "name FR", "samenvatting": "summary FR"}
        response = self.client.put(path, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_vertaling(self):
        self.producttype.set_current_language("en")
        self.producttype.naam = "name EN"
        self.producttype.samenvatting = "summary EN"
        self.producttype.save()

        path = reverse("producttype-vertaling", args=(self.producttype.uuid, "en"))

        data = {"naam": "name EN 2"}
        response = self.client.patch(path, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.producttype.refresh_from_db()
        self.assertEqual(self.producttype.naam, "name EN 2")

    def test_delete_nonexistent_vertaling(self):
        path = reverse("producttype-vertaling", args=(self.producttype.uuid, "en"))

        response = self.client.delete(path)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_nl_vertaling(self):
        path = reverse("producttype-vertaling", args=(self.producttype.uuid, "nl"))

        response = self.client.delete(path)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_vertaling(self):
        self.producttype.set_current_language("en")
        self.producttype.naam = "name EN"
        self.producttype.samenvatting = "summary EN"
        self.producttype.save()

        path = reverse("producttype-vertaling", args=(self.producttype.uuid, "en"))

        response = self.client.delete(path)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.producttype.refresh_from_db()
        self.assertFalse(self.producttype.has_translation("en"))

    def test_nl_content(self):
        element1 = ContentElementFactory.create(producttype=self.producttype)
        element2 = ContentElementFactory.create(producttype=self.producttype)

        path = reverse("producttype-content", args=(self.producttype.uuid,))
        response = self.client.get(path, headers={"Accept-Language": "nl"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertCountEqual(
            response.data,
            [
                {
                    "uuid": str(element1.uuid),
                    "taal": "nl",
                    "content": element1.content,
                    "aanvullende_informatie": element1.aanvullende_informatie,
                    "labels": [],
                },
                {
                    "uuid": str(element2.uuid),
                    "taal": "nl",
                    "content": element2.content,
                    "aanvullende_informatie": element2.aanvullende_informatie,
                    "labels": [],
                },
            ],
        )

    def test_en_content_and_fallback(self):
        element1 = ContentElementFactory.create(producttype=self.producttype)
        element1.set_current_language("en")
        element1.content = "EN content"
        element1.save()

        element2 = ContentElementFactory.create(producttype=self.producttype)

        path = reverse("producttype-content", args=(self.producttype.uuid,))
        response = self.client.get(path, headers={"Accept-Language": "en"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertCountEqual(
            response.data,
            [
                {
                    "uuid": str(element1.uuid),
                    "taal": "en",
                    "content": "EN content",
                    "aanvullende_informatie": "",
                    "labels": [],
                },
                {
                    "uuid": str(element2.uuid),
                    "taal": "nl",
                    "content": element2.content,
                    "aanvullende_informatie": "",
                    "labels": [],
                },
            ],
        )
