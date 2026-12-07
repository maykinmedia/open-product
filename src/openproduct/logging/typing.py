from __future__ import annotations

from dataclasses import dataclass
from typing import (
    TYPE_CHECKING,
    Dict,
    List,
    NotRequired,
    Self,
    TypedDict,
    Union,
)

if TYPE_CHECKING:
    from openproduct.accounts.models import User


class ActingUser(TypedDict):
    identifier: int | str
    display_name: str


class MetadataDict(TypedDict):
    """
    Optimistic model for the metadata - unfortunately we can't add DB constraints.
    """

    event: str
    acting_user: ActingUser
    _cached_object_repr: NotRequired[str]


class NonEmptyStr(str):
    """A str whose constructor rejects ''."""

    def __new__(cls, value: str) -> Self:
        if not value:
            raise ValueError("NonEmptyStr cannot be empty.")
        return super().__new__(cls, value)


type UserId = NonEmptyStr | int


@dataclass(frozen=True)
class ExternalActor:
    """
    An actor that is not a Django user, e.g. an external system or an automation.
    """

    identifier: UserId
    display_name: NonEmptyStr


type Actor = User | ExternalActor


class AuditExtra(TypedDict, total=False):
    object_data: JSONObject
    remarks: str


JSONPrimitive = str | int | float | bool | None
# Forward declaration for JSONValue to reference JSONObject
JSONValue = Union[JSONPrimitive, "JSONObject", List["JSONValue"]]
# JSONObject is a dictionary with string keys and JSONValue values
JSONObject = Dict[str, JSONValue]
