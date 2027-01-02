"""Define tests for group endpoints."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

import aiohttp
import aiohttp.web_response
import pytest

from ptr727_aiopurpleair import API
from ptr727_aiopurpleair.const import LocationType
from ptr727_aiopurpleair.errors import InternalServerError, InvalidRequestError
from ptr727_aiopurpleair.models.sensors import SensorModel
from tests.common import TEST_API_KEY, MockServer, load_fixture


@pytest.mark.asyncio
async def test_get_groups(aresponses: MockServer) -> None:
    """Test the GET /groups endpoint.

    Args:
        aresponses: An aresponses server.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/groups",
        "get",
        response=aiohttp.web_response.json_response(json.loads(load_fixture("get_groups_response.json")), status=200),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        response = await api.groups.async_get_groups()
        assert response.api_version == "V1.2.0-1.1.45"
        assert response.timestamp_utc == datetime(2022, 11, 3, 19, 26, 29, tzinfo=UTC)
        assert response.data_timestamp_utc == datetime(2022, 11, 3, 19, 25, 31, tzinfo=UTC)
        assert len(response.groups) == 2
        assert response.groups[0].id == 1234
        assert response.groups[0].name == "My Sensors"
        assert response.groups[0].created_utc == datetime(2021, 9, 29, 22, 46, 14, tzinfo=UTC)

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_create_group(aresponses: MockServer) -> None:
    """Test the POST /groups endpoint.

    Args:
        aresponses: An aresponses server.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/groups",
        "post",
        response=aiohttp.web_response.json_response(json.loads(load_fixture("create_group_response.json")), status=201),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        response = await api.groups.async_create_group("My Sensors")
        assert response.api_version == "V1.2.0-1.1.45"
        assert response.group_id == 1234
        assert response.timestamp_utc == datetime(2022, 11, 3, 19, 26, 29, tzinfo=UTC)

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_get_group(aresponses: MockServer) -> None:
    """Test the GET /groups/:group_id endpoint.

    Args:
        aresponses: An aresponses server.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/groups/1234",
        "get",
        response=aiohttp.web_response.json_response(json.loads(load_fixture("get_group_response.json")), status=200),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        response = await api.groups.async_get_group(1234)
        assert response.group_id == 1234
        assert len(response.members) == 2
        assert response.members[0].id == 5678
        assert response.members[0].sensor_index == 131075
        assert response.members[0].created_utc == datetime(2021, 9, 29, 22, 46, 40, tzinfo=UTC)

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_delete_group(aresponses: MockServer) -> None:
    """Test the DELETE /groups/:group_id endpoint (204, no body).

    Args:
        aresponses: An aresponses server.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/groups/1234",
        "delete",
        response=aiohttp.web_response.Response(status=204, text=""),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        # Widened to object, so the runtime return value is still asserted.
        delete: Callable[[int], Awaitable[object]] = api.groups.async_delete_group
        assert await delete(1234) is None

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_create_member(aresponses: MockServer) -> None:
    """Test the POST /groups/:group_id/members endpoint.

    Args:
        aresponses: An aresponses server.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/groups/1234/members",
        "post",
        response=aiohttp.web_response.json_response(
            json.loads(load_fixture("create_member_response.json")), status=201
        ),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        response = await api.groups.async_create_member(1234, sensor_index=131075, location_type=LocationType.OUTSIDE)
        assert response.group_id == 1234
        assert response.member_id == 5678

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_create_member_requires_identifier() -> None:
    """A member request without a sensor identifier raises before any request."""
    api = API(TEST_API_KEY)
    with pytest.raises(InvalidRequestError) as err:
        await api.groups.async_create_member(1234, owner_email="a@b.com")
    assert "must pass either sensor_index or sensor_id" in str(err.value)


@pytest.mark.asyncio
async def test_delete_member(aresponses: MockServer) -> None:
    """Test the DELETE /groups/:group_id/members/:member_id endpoint.

    Args:
        aresponses: An aresponses server.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/groups/1234/members/5678",
        "delete",
        response=aiohttp.web_response.Response(status=204, text=""),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        # Widened to object, so the runtime return value is still asserted.
        delete: Callable[[int, int], Awaitable[object]] = api.groups.async_delete_member
        assert await delete(1234, 5678) is None

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_get_members(aresponses: MockServer) -> None:
    """Test the GET /groups/:group_id/members endpoint.

    Args:
        aresponses: An aresponses server.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/groups/1234/members",
        "get",
        response=aiohttp.web_response.json_response(json.loads(load_fixture("get_members_response.json")), status=200),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        response = await api.groups.async_get_members(1234, fields=["name", "latitude", "longitude"])
        assert response.group_id == 1234
        assert response.max_age == 604800
        assert response.firmware_default_version == "7.02"
        assert response.data == {
            131075: SensorModel(
                sensor_index=131075,
                name="Mariners Bluff",
                latitude=33.51511,
                longitude=-117.67972,
            ),
            131079: SensorModel(
                sensor_index=131079,
                name="BRSKBV-outside",
                latitude=37.75315,
                longitude=-122.44364,
            ),
        }

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_get_member(aresponses: MockServer) -> None:
    """Test the GET /groups/:group_id/members/:member_id endpoint.

    Args:
        aresponses: An aresponses server.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/groups/1234/members/5678",
        "get",
        response=aiohttp.web_response.json_response(json.loads(load_fixture("get_member_response.json")), status=200),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        response = await api.groups.async_get_member(1234, 5678, fields=["name"])
        assert response.group_id == 1234
        assert response.member_id == 5678
        assert response.sensor.sensor_index == 131075
        assert response.sensor.name == "Mariners Bluff"

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_get_member_history_csv(aresponses: MockServer) -> None:
    """Test the GET /groups/:group_id/members/:member_id/history/csv endpoint.

    Args:
        aresponses: An aresponses server.
    """
    csv = load_fixture("get_sensor_history_response.csv")
    aresponses.add(
        "api.purpleair.com",
        "/v1/groups/1234/members/5678/history/csv",
        "get",
        response=aiohttp.web_response.Response(status=200, text=csv, content_type="text/csv"),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        result = await api.groups.async_get_member_history_csv(
            1234,
            5678,
            ["humidity", "pm2.5_atm"],
            start_timestamp_utc=datetime(2022, 11, 1, tzinfo=UTC),
            end_timestamp_utc=datetime(2022, 11, 3, tzinfo=UTC),
            average=60,
        )
        assert result == csv
        assert result.startswith("time_stamp,sensor_index,humidity,pm2.5_atm")

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_get_member_history_csv_incomplete(aresponses: MockServer) -> None:
    """Test that a member history response that ended early raises rather than returning part of the data.

    Args:
        aresponses: An aresponses server.
    """
    csv = f"{load_fixture('get_sensor_history_response.csv')}InternalServerError: Synthesised description.\n"
    aresponses.add(
        "api.purpleair.com",
        "/v1/groups/1234/members/5678/history/csv",
        "get",
        response=aiohttp.web_response.Response(status=200, text=csv, content_type="text/csv"),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        with pytest.raises(InternalServerError, match="Synthesised description"):
            _ = await api.groups.async_get_member_history_csv(1234, 5678, ["humidity"])

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
@pytest.mark.parametrize("max_age", [60, 0])
async def test_get_members_sends_every_filter(aresponses: MockServer, max_age: int) -> None:
    """Every filter the caller passes reaches the API under its own query name.

    Args:
        aresponses: An aresponses server.
        max_age: The age filter to pass, 0 being a real value rather than an absent one.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/groups/1/members",
        "get",
        response=aiohttp.web_response.json_response(json.loads(load_fixture("get_members_response.json")), status=200),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        await api.groups.async_get_members(
            1,
            ["name"],
            location_type=LocationType.INSIDE,
            max_age=max_age,
            modified_since_utc=datetime(2022, 11, 3, 15, 46, 21, tzinfo=UTC),
            nw_latitude=2.0,
            nw_longitude=1.0,
            read_keys=["EXAMPLEREADKEY"],
            se_latitude=1.0,
            se_longitude=2.0,
            sensor_indices=[131075, 131079],
        )

    assert dict(aresponses.history[0].request.query) == {
        "fields": "name",
        "location_type": "1",
        "max_age": str(max_age),
        "modified_since": "1667490381",
        "nwlat": "2.0",
        "nwlng": "1.0",
        "read_keys": "EXAMPLEREADKEY",
        "selat": "1.0",
        "selng": "2.0",
        "show_only": "131075,131079",
    }
