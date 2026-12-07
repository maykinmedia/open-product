from __future__ import annotations

from typing import Unpack, assert_never

from django.db import models

from openproduct.accounts.models import User

from .constants import Events
from .models import TimelineLogProxy
from .typing import (
    ActingUser,
    Actor,
    AuditExtra,
    ExternalActor,
    JSONObject,
    MetadataDict,
    NonEmptyStr,
)

__all__ = [
    # admin
    "audit_admin_create",
    "audit_admin_read",
    "audit_admin_update",
    "audit_admin_delete",
    # api
    "audit_api_create",
    "audit_api_read",
    "audit_api_update",
    "audit_api_delete",
    "audit_api_download",
]


def acting_user(actor: Actor) -> ActingUser:
    match actor:
        case User():
            return {
                "identifier": actor.pk,
                "display_name": actor.get_full_name() or actor.username,
            }
        case ExternalActor(identifier=identifier, display_name=display_name):
            return {"identifier": identifier, "display_name": display_name}
        case _:  # pragma: no cover
            assert_never(actor)


def _audit_event(
    *,
    content_object: models.Model,
    event: Events,
    actor: Actor,
    **extra: Unpack[AuditExtra],
) -> None:
    metadata: MetadataDict = {"event": event, "acting_user": acting_user(actor)}
    TimelineLogProxy.objects.create(
        content_object=content_object,
        extra_data={**metadata, **extra},
        user=actor if isinstance(actor, User) else None,
    )


# Admin tooling:


def audit_admin_create(
    *,
    content_object: models.Model,
    actor: User,
    object_data: JSONObject,
) -> None:
    _audit_event(
        content_object=content_object,
        event=Events.create,
        actor=actor,
        object_data=object_data,
    )


def audit_admin_read(
    *,
    content_object: models.Model,
    actor: User,
) -> None:
    _audit_event(
        content_object=content_object,
        event=Events.read,
        actor=actor,
    )


def audit_admin_update(
    *,
    content_object: models.Model,
    actor: User,
    object_data: JSONObject,
) -> None:
    _audit_event(
        content_object=content_object,
        event=Events.update,
        actor=actor,
        object_data=object_data,
    )


def audit_admin_delete(
    *,
    content_object: models.Model,
    actor: User,
    object_data: JSONObject,
) -> None:
    _audit_event(
        content_object=content_object,
        event=Events.delete,
        actor=actor,
        object_data=object_data,
    )


# Api tooling:


def audit_api_create(
    *,
    content_object: models.Model,
    actor: Actor,
    object_data: JSONObject,
    remarks: str,
) -> None:
    _audit_event(
        content_object=content_object,
        event=Events.create,
        actor=actor,
        object_data=object_data,
        remarks=remarks,
    )


def audit_api_read(
    *,
    content_object: models.Model,
    actor: Actor,
    remarks: str,
) -> None:
    _audit_event(
        content_object=content_object,
        event=Events.read,
        actor=actor,
        remarks=remarks,
    )


def audit_api_update(
    *,
    content_object: models.Model,
    actor: Actor,
    object_data: JSONObject,
    remarks: str,
) -> None:
    _audit_event(
        content_object=content_object,
        event=Events.update,
        actor=actor,
        object_data=object_data,
        remarks=remarks,
    )


def audit_api_delete(
    *,
    content_object: models.Model,
    actor: Actor,
    object_data: JSONObject,
    remarks: str,
) -> None:
    _audit_event(
        content_object=content_object,
        event=Events.delete,
        actor=actor,
        object_data=object_data,
        remarks=remarks,
    )


def audit_api_download(
    *,
    content_object: models.Model,
    actor: Actor,
    remarks: str,
) -> None:
    _audit_event(
        content_object=content_object,
        event=Events.download,
        actor=actor,
        remarks=remarks,
    )


AUTOMATION_ACTOR = ExternalActor(
    identifier=NonEmptyStr("-"), display_name=NonEmptyStr("Automation")
)


def audit_automation_update(
    content_object: models.Model,
    remarks: str,
) -> None:
    _audit_event(
        content_object=content_object,
        event=Events.update,
        actor=AUTOMATION_ACTOR,
        remarks=remarks,
    )
