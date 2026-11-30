from django.test import SimpleTestCase, TestCase

from openproduct.accounts.tests.factories import UserFactory

from ..constants import Events
from ..logevent import _audit_event, acting_user
from ..models import TimelineLogProxy
from ..typing import ExternalActor, NonEmptyStr


class LogEventTests(TestCase):
    def test_django_user_actor(self):
        user = UserFactory.create(first_name="Jan", last_name="Jansen")
        _audit_event(content_object=user, event=Events.read, actor=user)

        log = TimelineLogProxy.objects.get()
        assert log.extra_data is not None
        self.assertEqual(log.user, user)
        self.assertEqual(
            log.extra_data["acting_user"],
            {"identifier": user.pk, "display_name": "Jan Jansen"},
        )

    def test_django_user_actor_without_full_name_uses_username(self):
        user = UserFactory.create(first_name="", last_name="")
        _audit_event(content_object=user, event=Events.read, actor=user)

        log = TimelineLogProxy.objects.get()
        assert log.extra_data is not None
        self.assertEqual(log.extra_data["acting_user"]["display_name"], user.username)

    def test_external_actor(self):
        obj = UserFactory.create()
        _audit_event(
            content_object=obj,
            event=Events.read,
            actor=ExternalActor(
                identifier=NonEmptyStr("ext-1"), display_name=NonEmptyStr("External")
            ),
        )

        log = TimelineLogProxy.objects.get()
        assert log.extra_data is not None
        self.assertIsNone(log.user)
        self.assertEqual(
            log.extra_data["acting_user"],
            {"identifier": "ext-1", "display_name": "External"},
        )

    def test_non_empty_str_rejects_empty_string(self):
        with self.assertRaises(ValueError):
            NonEmptyStr("")


class ActingUserTests(SimpleTestCase):
    def test_external_actor(self):
        actor = ExternalActor(
            identifier=NonEmptyStr("ext-1"), display_name=NonEmptyStr("Ext")
        )
        self.assertEqual(
            acting_user(actor), {"identifier": "ext-1", "display_name": "Ext"}
        )

    def test_external_actor_int_identifier(self):
        actor = ExternalActor(identifier=42, display_name=NonEmptyStr("Ext"))
        self.assertEqual(acting_user(actor), {"identifier": 42, "display_name": "Ext"})
