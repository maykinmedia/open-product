from uuid import uuid4

from django.urls import reverse_lazy

from rest_framework import status

from openproduct.producttypen.tests.factories import LinkFactory
from openproduct.utils.tests.cases import BaseApiTestCase


class TestLinkFilters(BaseApiTestCase):
    is_superuser = True
    path = reverse_lazy("link-list")

    def test_naam_filter(self):
        LinkFactory.create(naam="organisatie a")
        LinkFactory.create(naam="organisatie b")

        response = self.client.get(self.path, {"naam": "organisatie b"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["naam"], "organisatie b")

    def test_naam_contains_filter(self):
        LinkFactory.create(naam="organisatie a")
        LinkFactory.create(naam="organisatie b")

        response = self.client.get(self.path, {"naam__contains": "atie b"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["naam"], "organisatie b")

    def test_url_filter(self):
        LinkFactory.create(url="https://google.com")
        LinkFactory.create(url="https://maykin.nl")

        response = self.client.get(self.path, {"url": "https://maykin.nl"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["url"], "https://maykin.nl")

    def test_url_contains_filter(self):
        LinkFactory.create(url="https://google.com")
        LinkFactory.create(url="https://maykin.nl")

        response = self.client.get(self.path, {"url__contains": "maykin"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["url"], "https://maykin.nl")

    def test_producttype_code_filter(self):
        producttype_uuid = uuid4()
        LinkFactory.create(producttype__code="123")
        LinkFactory.create(
            producttype__code="8234098q2730492873", producttype__uuid=producttype_uuid
        )

        response = self.client.get(
            self.path, {"producttype__code": "8234098q2730492873"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["producttype_uuid"], producttype_uuid
        )

    def test_producttype_uuid_filter(self):
        producttype_uuid = uuid4()
        LinkFactory.create(producttype__uuid=producttype_uuid)
        LinkFactory.create(producttype__uuid=uuid4())

        response = self.client.get(self.path + f"?producttype__uuid={producttype_uuid}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["producttype_uuid"], producttype_uuid
        )

    def test_producttype_upn_filter(self):
        producttype_uuid = uuid4()
        LinkFactory.create(
            producttype__uniforme_product_naam__naam="parkeervergunning",
            producttype__uuid=producttype_uuid,
        )
        LinkFactory.create(producttype__uniforme_product_naam__naam="aanbouw")

        response = self.client.get(
            self.path, {"uniforme_product_naam": "parkeervergunning"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["producttype_uuid"], producttype_uuid
        )

    def test_producttype_naam_filter(self):
        producttype_uuid = uuid4()
        LinkFactory.create(
            producttype__naam="parkeervergunning", producttype__uuid=producttype_uuid
        )
        LinkFactory.create(producttype__naam="aanbouw")

        with self.subTest("exact"):
            response = self.client.get(
                self.path, {"producttype__naam": "parkeervergunning"}
            )

            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)
            self.assertEqual(
                response.data["results"][0]["producttype_uuid"], producttype_uuid
            )

        with self.subTest("icontains"):
            response = self.client.get(
                self.path, {"producttype__naam__icontains": "vergunning"}
            )

            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)
            self.assertEqual(
                response.data["results"][0]["producttype_uuid"], producttype_uuid
            )

    def test_ordering(self):
        a = LinkFactory.create(naam="a")
        b = LinkFactory.create(naam="b")
        c = LinkFactory.create(naam="c")

        cases = (
            ("default (-id)", {}, [c, b, a]),
            ("naam", {"ordering": "naam"}, [a, b, c]),
            ("-naam", {"ordering": "-naam"}, [c, b, a]),
            ("id", {"ordering": "id"}, [a, b, c]),
            ("-id", {"ordering": "-id"}, [c, b, a]),
        )

        for name, params, expected in cases:
            with self.subTest(name):
                response = self.client.get(self.path, params)

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(
                    [str(result["uuid"]) for result in response.data["results"]],
                    [str(obj.uuid) for obj in expected],
                )

    def test_ordering_multiple_fields(self):
        a1 = LinkFactory.create(naam="a")
        b = LinkFactory.create(naam="b")
        a2 = LinkFactory.create(naam="a")

        cases = (
            ("naam,id", [a1, a2, b]),
            ("naam,-id", [a2, a1, b]),
            ("-naam,id", [b, a1, a2]),
            ("-naam,-id", [b, a2, a1]),
        )

        for ordering, expected in cases:
            with self.subTest(ordering):
                response = self.client.get(self.path, {"ordering": ordering})

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(
                    [str(result["uuid"]) for result in response.data["results"]],
                    [str(obj.uuid) for obj in expected],
                )
