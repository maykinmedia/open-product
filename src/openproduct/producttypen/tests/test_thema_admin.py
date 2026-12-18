from django.test import TestCase
from django.urls import reverse

from maykin_2fa.test import disable_admin_mfa

from openproduct.accounts.tests.factories import UserFactory

from .factories import ProductTypeFactory, ThemaFactory


@disable_admin_mfa()
class TestThemaAdminTree(TestCase):
    def setUp(self):
        super().setUp()
        self.user = UserFactory.create(superuser=True)
        self.client.force_login(self.user)

    def test_changelist_is_ordered_as_tree(self):
        vervoer = ThemaFactory.create(naam="vervoer")
        afval = ThemaFactory.create(naam="afval")
        fiets = ThemaFactory.create(naam="fiets", hoofd_thema=vervoer)
        auto = ThemaFactory.create(naam="auto", hoofd_thema=vervoer)
        parkeren = ThemaFactory.create(naam="parkeren", hoofd_thema=auto)

        response = self.client.get(reverse("admin:producttypen_thema_changelist"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [(thema, thema.tree_depth) for thema in response.context["cl"].result_list],
            [
                (afval, 0),
                (vervoer, 0),
                (auto, 1),
                (parkeren, 2),
                (fiets, 1),
            ],
        )

    def test_changelist_shows_linked_producttypen(self):
        thema = ThemaFactory.create()
        producttype_a = ProductTypeFactory.create(code="A")
        producttype_b = ProductTypeFactory.create(code="B")
        producttype_a.themas.add(thema)
        producttype_b.themas.add(thema)

        response = self.client.get(reverse("admin:producttypen_thema_changelist"))

        self.assertContains(
            response,
            '<details class="thema-tree__producttypen" style="margin-left:0px">'
            "<summary>2 producttypen</summary>"
            '<ul><li><a href="{}">A</a></li><li><a href="{}">B</a></li></ul>'
            "</details>".format(
                reverse(
                    "admin:producttypen_producttype_change", args=(producttype_a.pk,)
                ),
                reverse(
                    "admin:producttypen_producttype_change", args=(producttype_b.pk,)
                ),
            ),
            html=True,
        )
        self.assertContains(
            response,
            '<a href="{}">{}</a>'.format(
                reverse("admin:producttypen_thema_change", args=(thema.pk,)),
                thema.naam,
            ),
            html=True,
        )
