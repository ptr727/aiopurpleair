"""Define request and response models for groups.

All group and member response shapes were captured from the live API. The opt-in
``tests/test_live_api.py`` groups round-trip re-verifies each of them except group
detail and member history CSV, which only the mocked suite covers. The
members-data reads reuse the sensors response shape with ``group_id``, and the
single-member read also carries ``member_id``. ``max_age`` and
``firmware_default_version`` are present but kept optional for robustness.
"""

# pylint: disable=too-few-public-methods
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import ConfigDict, Field, field_validator, model_validator

from ptr727_aiopurpleair.const import LocationType
from ptr727_aiopurpleair.helpers.model import PurpleAirBaseModel
from ptr727_aiopurpleair.helpers.validator import validate_timestamp
from ptr727_aiopurpleair.helpers.validator.sensors import validate_fields
from ptr727_aiopurpleair.models.sensors import SensorModel, build_sensors


class GroupSummary(PurpleAirBaseModel):
    """Define a group as listed by GET /v1/groups."""

    id: int
    name: str
    created_utc: datetime = Field(alias="created")

    validate_created_utc = field_validator("created_utc", mode="before")(validate_timestamp)


class GroupMember(PurpleAirBaseModel):
    """Define a member entry within a group's detail."""

    id: int
    sensor_index: int
    created_utc: datetime = Field(alias="created")

    validate_created_utc = field_validator("created_utc", mode="before")(validate_timestamp)


class GetGroupsResponse(PurpleAirBaseModel):
    """Define a response to GET /v1/groups."""

    api_version: str
    groups: list[GroupSummary]
    timestamp_utc: datetime = Field(alias="time_stamp")
    data_timestamp_utc: datetime = Field(alias="data_time_stamp")

    validate_timestamp_utc = field_validator("timestamp_utc", mode="before")(validate_timestamp)

    validate_data_timestamp_utc = field_validator("data_timestamp_utc", mode="before")(validate_timestamp)


class GetGroupResponse(PurpleAirBaseModel):
    """Define a response to GET /v1/groups/:group_id."""

    api_version: str
    group_id: int
    members: list[GroupMember]
    timestamp_utc: datetime = Field(alias="time_stamp")
    data_timestamp_utc: datetime = Field(alias="data_time_stamp")

    validate_timestamp_utc = field_validator("timestamp_utc", mode="before")(validate_timestamp)

    validate_data_timestamp_utc = field_validator("data_timestamp_utc", mode="before")(validate_timestamp)


class CreateGroupRequest(PurpleAirBaseModel):
    """Define a request to POST /v1/groups."""

    name: str


class CreateGroupResponse(PurpleAirBaseModel):
    """Define a response to POST /v1/groups."""

    api_version: str
    group_id: int
    timestamp_utc: datetime = Field(alias="time_stamp")

    validate_timestamp_utc = field_validator("timestamp_utc", mode="before")(validate_timestamp)


class CreateMemberRequest(PurpleAirBaseModel):
    """Define a request to POST /v1/groups/:group_id/members."""

    model_config = ConfigDict(hide_input_in_errors=True)

    sensor_index: int | None = None
    sensor_id: str | None = None
    owner_email: str | None = None
    location_type: int | None = None

    @model_validator(mode="before")
    @classmethod
    def validate_identifier_present(cls, values: dict[str, Any]) -> dict[str, Any]:
        """Require a sensor identifier.

        Args:
            values: The fields passed into the model.

        Returns:
            The fields.

        Raises:
            ValueError: Neither a sensor_index nor a sensor_id was provided.
        """
        if values.get("sensor_index") is None and values.get("sensor_id") is None:
            raise ValueError("must pass either sensor_index or sensor_id")
        return values

    @field_validator("location_type", mode="before")
    @classmethod
    def validate_location_type(cls, value: LocationType | int) -> int:
        """Validate the location type.

        Args:
            value: A LocationType value (or its integer form).

        Returns:
            The integer-based interpretation of a location type.
        """
        return value.value if isinstance(value, LocationType) else value


class CreateMemberResponse(PurpleAirBaseModel):
    """Define a response to POST /v1/groups/:group_id/members."""

    api_version: str
    group_id: int
    member_id: int
    timestamp_utc: datetime = Field(alias="time_stamp")

    validate_timestamp_utc = field_validator("timestamp_utc", mode="before")(validate_timestamp)


class GetMembersResponse(PurpleAirBaseModel):
    """Define a response to GET /v1/groups/:group_id/members.

    Mirrors GetSensorsResponse (fields + row-oriented data) with a ``group_id``.
    """

    fields: list[str]
    data: dict[int, SensorModel]

    api_version: str
    group_id: int
    max_age: int | None = None
    firmware_default_version: str | None = None
    timestamp_utc: datetime = Field(alias="time_stamp")
    data_timestamp_utc: datetime = Field(alias="data_time_stamp")

    validate_fields = field_validator("fields")(validate_fields)

    validate_data = field_validator("data", mode="before")(build_sensors)

    validate_timestamp_utc = field_validator("timestamp_utc", mode="before")(validate_timestamp)

    validate_data_timestamp_utc = field_validator("data_timestamp_utc", mode="before")(validate_timestamp)


class GetMemberResponse(PurpleAirBaseModel):
    """Define a response to GET /v1/groups/:group_id/members/:member_id.

    Mirrors GetSensorResponse (a single sensor) with ``group_id`` and
    ``member_id``.
    """

    api_version: str
    group_id: int
    member_id: int
    sensor: SensorModel
    data_timestamp_utc: datetime = Field(alias="data_time_stamp")
    timestamp_utc: datetime = Field(alias="time_stamp")

    validate_data_timestamp_utc = field_validator("data_timestamp_utc", mode="before")(validate_timestamp)

    validate_timestamp_utc = field_validator("timestamp_utc", mode="before")(validate_timestamp)
