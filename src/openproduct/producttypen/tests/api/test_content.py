from django.urls import reverse, reverse_lazy
from django.utils.translation import gettext as _

from rest_framework import status
from rest_framework.test import APIClient
from vng_api_common.tests import get_validation_errors

from openproduct.producttypen.models import ContentElement, ContentLabel
from openproduct.utils.tests.cases import BaseApiTestCase

from ..factories import ContentElementFactory, ContentLabelFactory, ProductTypeFactory


class TestContentElement(BaseApiTestCase):
    is_superuser = True
    path = reverse_lazy("content-list")

    def setUp(self):
        super().setUp()
        self.producttype = ProductTypeFactory.create()
        self.label = ContentLabel.objects.create(naam="voorwaarden")

        self.data = {
            "labels": [self.label.naam],
            "content": "Voorwaarden",
            "producttype_uuid": self.producttype.uuid,
        }
        self.content_element = ContentElementFactory(
            content="Test Content", producttype=self.producttype
        )

        self.content_element.labels.add(self.label)
        self.content_element.save()

        self.detail_path = reverse("content-detail", args=[self.content_element.uuid])

    def test_read_content_element_without_credentials_returns_error(self):
        response = APIClient().get(self.path)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_required_fields(self):
        response = self.client.post(self.path, {})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        error = get_validation_errors(response, "content")

        self.assertIsNotNone(error)
        self.assertEqual(error["code"], "required")
        self.assertEqual(error["reason"], _("This field is required."))

    def test_create_content_element(self):
        response = self.client.post(self.path, self.data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ContentElement.objects.count(), 2)

        response.data.pop("uuid")
        expected_data = {
            "labels": [self.label.naam],
            "titel": "",
            "content": "Voorwaarden",
            "aanvullende_informatie": "",
            "producttype_uuid": self.producttype.uuid,
            "thema_uuid": None,
            "taal": "nl",
        }
        self.assertEqual(response.data, expected_data)

    def test_create_content_element_with_thema(self):
        from openproduct.producttypen.tests.factories import ThemaFactory

        thema = ThemaFactory.create()

        data = {
            "labels": [self.label.naam],
            "content": "Voorwaarden",
            "thema_uuid": thema.uuid,
        }

        response = self.client.post(self.path, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ContentElement.objects.count(), 2)

        response.data.pop("uuid")
        expected_data = {
            "labels": [self.label.naam],
            "titel": "",
            "content": "Voorwaarden",
            "aanvullende_informatie": "",
            "producttype_uuid": None,
            "thema_uuid": thema.uuid,
            "taal": "nl",
        }
        self.assertEqual(response.data, expected_data)

    def test_create_content_element_with_language_header(self):
        for header in [{"Accept-Language": "en"}, {"Content-Language": "en"}]:
            with self.subTest(f"{header} should set default language only"):
                response = self.client.post(self.path, self.data, headers=header)

                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                self.assertEqual(response.data["taal"], "nl")
                self.assertEqual(response.data["content"], self.data["content"])
                self.assertEqual(response.headers["Content-Language"], "nl")

                element = ContentElement.objects.get(uuid=response.data["uuid"])
                element.set_current_language("nl")
                self.assertEqual(element.content, self.data["content"])

    def test_update_content_element(self):
        data = self.data | {"content": "update"}
        response = self.client.put(self.detail_path, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ContentElement.objects.count(), 1)
        self.assertEqual(ContentElement.objects.get().content, "update")

    def test_update_content_element_with_language_header(self):
        for header in [{"Accept-Language": "en"}, {"Content-Language": "en"}]:
            with self.subTest(f"{header} should set default language only"):
                response = self.client.put(self.detail_path, self.data, headers=header)

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data["taal"], "nl")
                self.assertEqual(response.data["content"], self.data["content"])
                self.assertEqual(response.headers["Content-Language"], "nl")

                element = ContentElement.objects.get(uuid=response.data["uuid"])
                element.set_current_language("nl")
                self.assertEqual(element.content, self.data["content"])

    def test_partial_update_content_element(self):
        data = {"content": "update"}
        response = self.client.patch(self.detail_path, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ContentElement.objects.count(), 1)
        self.assertEqual(ContentElement.objects.get().content, "update")

    def test_read_content_element(self):
        response = self.client.get(self.detail_path)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        expected_data = {
            "uuid": str(self.content_element.uuid),
            "titel": "",
            "content": self.content_element.content,
            "aanvullende_informatie": "",
            "labels": [
                self.label.naam,
            ],
            "producttype_uuid": self.producttype.uuid,
            "thema_uuid": None,
            "taal": "nl",
        }
        self.assertEqual(response.data, expected_data)

    def test_read_content_element_in_other_language(self):
        content_element = ContentElementFactory.create()
        content_element.set_current_language("en")
        content_element.content = "content element EN"
        content_element.save()

        path = reverse("content-detail", args=[content_element.uuid])

        response = self.client.get(path, headers={"Accept-Language": "en"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["content"], "content element EN")
        self.assertEqual(response.data["taal"], "en")

    def test_read_content_element_in_fallback_language(self):
        content_element = ContentElementFactory.create(content="content element NL")
        path = reverse("content-detail", args=[content_element.uuid])

        response = self.client.get(path, headers={"Accept-Language": "de"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["content"], "content element NL")
        self.assertEqual(response.data["taal"], "nl")

    def test_delete_content_element(self):
        response = self.client.delete(self.detail_path)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(ContentElement.objects.count(), 0)


class TestContentElementActions(BaseApiTestCase):
    is_superuser = True

    def setUp(self):
        super().setUp()
        self.content_element = ContentElementFactory.create()

    def test_put_vertaling(self):
        path = reverse("content-vertaling", args=(self.content_element.uuid, "en"))

        data = {"content": "content EN"}
        response = self.client.put(path, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {
                "uuid": str(self.content_element.uuid),
                "content": "content EN",
                "aanvullende_informatie": "",
            },
        )
        self.content_element.set_current_language("en")
        self.assertEqual(self.content_element.content, "content EN")

        self.content_element.set_current_language("nl")
        self.assertNotEqual(self.content_element.content, "content EN")

    def test_put_nl_vertaling(self):
        path = reverse("content-vertaling", args=(self.content_element.uuid, "nl"))

        data = {"content": "content NL"}
        response = self.client.put(path, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_put_vertaling_with_unsupported_language(self):
        path = reverse("content-vertaling", args=(self.content_element.uuid, "fr"))

        data = {"naam": "name FR", "samenvatting": "summary FR"}
        response = self.client.put(path, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_nonexistent_vertaling(self):
        path = reverse("content-vertaling", args=(self.content_element.uuid, "de"))

        response = self.client.delete(path)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_nl_vertaling(self):
        path = reverse("content-vertaling", args=(self.content_element.uuid, "nl"))

        response = self.client.delete(path)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_vertaling(self):
        self.content_element.set_current_language("en")
        self.content_element.content = "content EN"
        self.content_element.save()

        path = reverse("content-vertaling", args=(self.content_element.uuid, "en"))

        response = self.client.delete(path)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.content_element.refresh_from_db()
        self.assertFalse(self.content_element.has_translation("en"))


class TestContentLabel(BaseApiTestCase):
    is_superuser = True
    path = reverse_lazy("contentlabel-list")

    def test_read_content_labels(self):
        label1 = ContentLabelFactory.create()
        label2 = ContentLabelFactory.create()

        response = self.client.get(self.path)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        expected_data = [
            {
                "naam": label1.naam,
            },
            {
                "naam": label2.naam,
            },
        ]
        self.assertCountEqual(response.data["results"], expected_data)
