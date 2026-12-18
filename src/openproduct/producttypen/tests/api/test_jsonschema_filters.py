from django.urls import reverse_lazy

from rest_framework import status

from openproduct.producttypen.tests.factories import JsonSchemaFactory
from openproduct.utils.tests.cases import BaseApiTestCase


class TestJsonSchemaFilters(BaseApiTestCase):
    is_superuser = True
    path = reverse_lazy("schema-list")

    def test_naam_filter(self):
        JsonSchemaFactory.create(naam="schema a", schema={})
        JsonSchemaFactory.create(naam="schema b", schema={})

        response = self.client.get(self.path, {"naam": "schema b"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["naam"], "schema b")

    def test_naam_contains_filter(self):
        JsonSchemaFactory.create(naam="schema a", schema={})
        JsonSchemaFactory.create(naam="schema b", schema={})

        response = self.client.get(self.path, {"naam__contains": "b"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["naam"], "schema b")

    def test_ordering(self):
        a = JsonSchemaFactory.create(naam="a", schema={})
        b = JsonSchemaFactory.create(naam="b", schema={})
        c = JsonSchemaFactory.create(naam="c", schema={})

        cases = (
            ("default (naam)", {}, [a, b, c]),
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
                    [result["naam"] for result in response.data["results"]],
                    [obj.naam for obj in expected],
                )
