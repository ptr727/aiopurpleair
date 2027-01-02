"""Define tests for the API object."""

from __future__ import annotations

import json
import traceback
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock

import aiohttp
import aiohttp.web_response
import pytest
from multidict import CIMultiDict, CIMultiDictProxy
from pydantic import ValidationError
from yarl import URL

from ptr727_aiopurpleair import API
from ptr727_aiopurpleair.errors import (
    ApiDisabledError,
    ApiKeyRestrictedError,
    ApiKeyTypeMismatchError,
    DataInitializingError,
    InternalServerError,
    InvalidApiKeyError,
    InvalidAverageError,
    InvalidBoundingBoxError,
    InvalidCfError,
    InvalidDataReadKeyError,
    InvalidFieldValueError,
    InvalidJsonPayloadError,
    InvalidLocationTypeError,
    InvalidMaxAgeError,
    InvalidModifiedSinceError,
    InvalidParameterValueError,
    InvalidRequestError,
    InvalidRequestUrlError,
    InvalidShowValueError,
    InvalidTimestampError,
    InvalidTimestampSpanError,
    InvalidTokenError,
    MissingFieldsParameterError,
    MissingJsonPayloadError,
    MissingRequiredParameterError,
    NotFoundError,
    PaymentRequiredError,
    ProjectArchivedError,
    PurpleAirError,
    RateLimitExceededError,
    RequestError,
    RequiresHttpsError,
    UnsupportedRequestMethodError,
    raise_csv_error,
    raise_error,
)
from ptr727_aiopurpleair.helpers.model import PurpleAirBaseModel
from ptr727_aiopurpleair.models.groups import CreateMemberRequest, GetMembersResponse
from ptr727_aiopurpleair.models.keys import ApiKeyType, GetKeysResponse
from ptr727_aiopurpleair.models.sensors import (
    GetSensorHistoryRequest,
    GetSensorHistoryResponse,
    GetSensorRequest,
    GetSensorsRequest,
    GetSensorsResponse,
)
from tests.common import TEST_API_KEY, MockServer, load_fixture


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error_fixture_filename,err_type,status_code",
    [
        ("error_invalid_api_key_response.json", InvalidApiKeyError, 403),
        ("error_missing_api_key_response.json", InvalidApiKeyError, 403),
        ("error_not_found_response.json", NotFoundError, 404),
        ("error_unknown_response.json", RequestError, 500),
    ],
)
async def test_api_error(
    aresponses: MockServer,
    err_type: type[RequestError],
    error_fixture_filename: str,
    status_code: int,
) -> None:
    """Test an invalid API call.

    Args:
        aresponses: An aresponses server.
        err_type: A subclass of PurpleAirError.
        error_fixture_filename: A fixture that contains an error API response.
        status_code: An HTTP status code.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/bad_endpoint",
        "get",
        response=aiohttp.web_response.json_response(
            json.loads(load_fixture(error_fixture_filename)), status=status_code
        ),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        with pytest.raises(err_type):
            await api.async_request("get", "/bad_endpoint", GetKeysResponse)

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error_code,err_type,base_type,status_code",
    [
        ("ApiKeyTypeMismatchError", ApiKeyTypeMismatchError, InvalidApiKeyError, 403),
        ("ApiKeyRestrictedError", ApiKeyRestrictedError, InvalidApiKeyError, 403),
        ("ApiDisabledError", ApiDisabledError, InvalidApiKeyError, 403),
        ("ProjectArchivedError", ProjectArchivedError, InvalidApiKeyError, 403),
        ("InvalidTokenError", InvalidTokenError, InvalidApiKeyError, 403),
        ("InvalidDataReadKeyError", InvalidDataReadKeyError, InvalidRequestError, 400),
        ("InvalidFieldValueError", InvalidFieldValueError, InvalidRequestError, 400),
        (
            "InvalidParameterValueError",
            InvalidParameterValueError,
            InvalidRequestError,
            400,
        ),
        (
            "MissingRequiredParameterError",
            MissingRequiredParameterError,
            InvalidRequestError,
            400,
        ),
        ("InvalidRequestUrlError", InvalidRequestUrlError, InvalidRequestError, 400),
        ("InvalidTimestampError", InvalidTimestampError, InvalidRequestError, 400),
        (
            "InvalidTimestampSpanError",
            InvalidTimestampSpanError,
            InvalidRequestError,
            400,
        ),
        ("InvalidAverageError", InvalidAverageError, InvalidRequestError, 400),
        (
            "MissingFieldsParameterError",
            MissingFieldsParameterError,
            InvalidRequestError,
            400,
        ),
        ("InvalidShowValueError", InvalidShowValueError, InvalidRequestError, 400),
        (
            "InvalidLocationTypeError",
            InvalidLocationTypeError,
            InvalidRequestError,
            400,
        ),
        (
            "InvalidModifiedSinceError",
            InvalidModifiedSinceError,
            InvalidRequestError,
            400,
        ),
        ("InvalidMaxAgeError", InvalidMaxAgeError, InvalidRequestError, 400),
        ("InvalidCfError", InvalidCfError, InvalidRequestError, 400),
        (
            "InvalidBoundingBoxError",
            InvalidBoundingBoxError,
            InvalidRequestError,
            400,
        ),
        ("MissingJsonPayloadError", MissingJsonPayloadError, InvalidRequestError, 415),
        ("InvalidJsonPayloadError", InvalidJsonPayloadError, InvalidRequestError, 400),
        (
            "UnsupportedRequestMethodError",
            UnsupportedRequestMethodError,
            InvalidRequestError,
            405,
        ),
        ("RequiresHttpsError", RequiresHttpsError, RequestError, 403),
        ("PaymentRequiredError", PaymentRequiredError, RequestError, 402),
        ("RateLimitExceededError", RateLimitExceededError, RequestError, 429),
    ],
)
async def test_api_error_codes(
    aresponses: MockServer,
    error_code: str,
    err_type: type[PurpleAirError],
    base_type: type[PurpleAirError],
    status_code: int,
) -> None:
    """Test the typed exception subclasses introduced for PurpleAir error codes.

    Each newly-mapped error code (HTTP 400/402/403/405/415/429 family) must
    raise its specific subclass and chain the aiohttp ClientError as
    `__cause__`. It must also inherit from RequestError, so existing
    `except RequestError:` catch-alls keep working. Pre-existing codes covered by
    `test_api_error` (ApiKeyMissingError, ApiKeyInvalidError, NotFoundError)
    are intentionally not duplicated here.

    Args:
        aresponses: An aresponses server.
        error_code: The PurpleAir API error-code string.
        err_type: The ptr727_aiopurpleair exception subclass that should be raised.
        base_type: The documented base class that must also catch the subclass.
        status_code: The HTTP status code the API returns for this error.
    """
    payload = {
        "api_version": "V1.0.11-0.0.41",
        "time_stamp": 1666903245,
        "error": error_code,
        "description": f"Synthesised description for {error_code}.",
    }

    aresponses.add(
        "api.purpleair.com",
        "/v1/bad_endpoint",
        "get",
        response=aiohttp.web_response.json_response(payload, status=status_code),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        with pytest.raises(err_type) as captured:
            await api.async_request("get", "/bad_endpoint", GetKeysResponse)
        assert isinstance(captured.value, base_type)
        assert isinstance(captured.value, RequestError)
        assert isinstance(captured.value.__cause__, aiohttp.ClientError)

    aresponses.assert_plan_strictly_followed()


async def test_api_error_payload_with_http_200(aresponses: MockServer) -> None:
    """Test that an error payload raises its subclass on an HTTP 200 response.

    Since API 1.2.2, DataInitializingError arrives with HTTP 200 rather than
    503, so no aiohttp ClientError is raised and none is chained as the cause.

    Args:
        aresponses: An aresponses server.
    """
    payload = {
        "api_version": "V1.2.2-1.1.45",
        "time_stamp": 1666903245,
        "error": "DataInitializingError",
        "description": "Synthesised description for DataInitializingError.",
    }

    aresponses.add(
        "api.purpleair.com",
        "/v1/sensors",
        "get",
        response=aiohttp.web_response.json_response(payload, status=200),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        with pytest.raises(DataInitializingError) as captured:
            await api.async_request("get", "/sensors", GetKeysResponse)
        assert isinstance(captured.value, RequestError)
        assert captured.value.__cause__ is None

    aresponses.assert_plan_strictly_followed()


def test_raise_error_isolates_cause_per_instance() -> None:
    """Regression: __cause__ must live on the instance, not the class.

    Previously raise_error set __cause__ as a class attribute, so the second
    raise of the same error type would inherit a stale __cause__ from the
    first.
    """
    resp = MagicMock(url="https://api.purpleair.com/v1/sensors/1")
    payload = {"error": "InvalidDataReadKeyError", "description": "first"}
    first_cause = aiohttp.ClientError("network blip")

    with pytest.raises(InvalidDataReadKeyError) as first:
        raise_error(resp, payload, first_cause)
    chained = first.value.__cause__
    assert str(chained) == "ClientError: network blip"

    with pytest.raises(InvalidDataReadKeyError) as second:
        try:
            raise RuntimeError("upstream context")
        except RuntimeError:
            raise_error(resp, {**payload, "description": "second"}, None)
    assert second.value.__cause__ is None
    assert second.value.__suppress_context__ is False
    assert isinstance(second.value.__context__, RuntimeError)
    assert first.value.__cause__ is chained


def test_raise_error_surfaces_http_error_without_payload() -> None:
    """An HTTP failure with no PurpleAir `error` key must not be swallowed.

    Without this, a non-PurpleAir HTTP error (proxy 502, HTML body, JSON in
    the wrong shape, etc.) reaches the caller as a confusing pydantic
    ValidationError instead of the original transport failure.
    """
    resp = MagicMock(url="https://api.purpleair.com/v1/sensors/1")
    cause = aiohttp.ClientError("502 Bad Gateway")

    with pytest.raises(RequestError) as captured:
        raise_error(resp, {"unexpected": "shape"}, cause)
    assert isinstance(captured.value.__cause__, aiohttp.ClientError)
    assert "502 Bad Gateway" in str(captured.value)

    raise_error(resp, {"unexpected": "shape"}, None)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "body", "err_type", "expected"),
    [
        (429, b'{"error": "RateLimitExceededError"}', RateLimitExceededError, "RateLimitExceededError"),
        (404, b'{"error": {"code": 404}}', RequestError, "{'code': 404}"),
        (400, b'{"error": "NewCodeError", "description": "x"}', RequestError, "NewCodeError: x"),
        (502, b"\xff\xfe bad gateway", RequestError, "Bad Gateway"),
        (429, b'{"error": "RateLimitExceededError", "description": "slow \xff"}', RateLimitExceededError, "slow"),
    ],
)
async def test_malformed_error_body(
    aresponses: MockServer, status: int, body: bytes, err_type: type[RequestError], expected: str
) -> None:
    """A malformed error body still raises a RequestError that carries the HTTP status.

    Args:
        aresponses: An aresponses server.
        status: The HTTP status the server answers with.
        body: The raw body the server answers with.
        err_type: The exception class that should be raised.
        expected: Text the message carries.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/keys",
        "get",
        response=aiohttp.web_response.Response(
            status=status, body=body, content_type="application/json", charset="utf-8"
        ),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        with pytest.raises(RequestError) as captured:
            await api.keys.async_check_api_key()

    assert type(captured.value) is err_type
    assert expected in str(captured.value)
    assert str(status) in str(captured.value.__cause__)


def test_error_payload_without_description_or_http_error() -> None:
    """An error code that arrives alone on an HTTP 200 is named in the message."""
    resp = MagicMock(url="https://api.purpleair.com/v1/sensors")
    with pytest.raises(DataInitializingError, match=r"DataInitializingError$"):
        raise_error(resp, {"error": "DataInitializingError"}, None)


CSV_HEADER = "time_stamp,sensor_index,humidity"
CSV_ROW = "1667336400,131075,37"


@pytest.mark.parametrize(
    ("last_line", "err_type"),
    [
        ("InternalServerError: The history data could not be read in time.", InternalServerError),
        ("InternalServerError,could not be read,in time", InternalServerError),
        ('"error","InternalServerError"', InternalServerError),
        ("NewCodeError: x", RequestError),
        ("The history data could not be read in time.", RequestError),
        (f"{CSV_ROW}InternalServerError: could not be read", InternalServerError),
        ("1667340000,13InternalServerError", InternalServerError),
    ],
)
@pytest.mark.parametrize("before", [f"{CSV_HEADER}\n{CSV_ROW}\n", f"{CSV_HEADER}\n", ""])
def test_incomplete_csv_raises(before: str, last_line: str, err_type: type[RequestError]) -> None:
    """A CSV response that ends with an error line raises whatever that line's format.

    Args:
        before: The part of the response sent before the error.
        last_line: The error line.
        err_type: The exception class that should be raised.
    """
    with pytest.raises(RequestError) as captured:
        raise_csv_error("/sensors/1/history/csv", f"{before}{last_line}\n")
    assert type(captured.value) is err_type
    assert last_line in str(captured.value)


@pytest.mark.parametrize("last_line", ["1667340000,13The history data could not be read.", "1667340000,13"])
def test_cut_off_csv_row_raises(last_line: str) -> None:
    """A last row with fewer cells than the header raises, with or without a message.

    Args:
        last_line: The cut-off row.
    """
    with pytest.raises(RequestError, match="Incomplete CSV response"):
        raise_csv_error("/sensors/1/history/csv", f"{CSV_HEADER}\n{CSV_ROW}\n{last_line}")


@pytest.mark.parametrize(
    "text",
    [
        "",
        CSV_HEADER,
        f"{CSV_HEADER}\n{CSV_ROW}",
        f"{CSV_HEADER}\r\n{CSV_ROW}\r\n",
        f"{CSV_HEADER}\n{CSV_ROW},\n",
        f"{CSV_HEADER},hardware\n{CSV_ROW},2.0+BME280, and more\n",
        '"time_stamp","sensor_index"\n"1667336400","131075"\n',
    ],
)
def test_complete_csv_does_not_raise(text: str) -> None:
    """A complete CSV response passes, with or without rows.

    Args:
        text: The CSV response body.
    """
    raise_csv_error("/sensors/1/history/csv", text)


@pytest.mark.asyncio
async def test_undecodable_success_body(aresponses: MockServer) -> None:
    """A success body that is not valid in its charset raises rather than returning altered text.

    Args:
        aresponses: An aresponses server.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/sensors/1/history/csv",
        "get",
        response=aiohttp.web_response.Response(body=b"name\n\xff\n", content_type="text/csv", charset="utf-8"),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        with pytest.raises(RequestError, match="Undecodable response from /sensors/1/history/csv"):
            await api.sensors.async_get_sensor_history_csv(1, ["name"])


ROW_MODELS = [GetSensorsResponse, GetMembersResponse, GetSensorHistoryResponse]

MALFORMED_BODIES: list[tuple[object, str]] = [
    ({}, "Field required"),
    ([], "valid dictionary"),
    ({"data": []}, "rows cannot be read without valid fields"),
    ({"fields": ["name"]}, "Field required"),
    ({"fields": [{}], "data": []}, "valid string"),
    ({"fields": ["name"], "data": 1}, "not a list of rows"),
    ({"fields": ["name"], "data": [1]}, "a row is not a list"),
    ({"fields": ["name"], "data": [[]]}, "shorter than"),
    ({"time_stamp": None}, "None is an invalid timestamp"),
    ({"time_stamp": 10**30}, "is an invalid timestamp"),
]


@pytest.mark.asyncio
@pytest.mark.parametrize("response_model", ROW_MODELS)
@pytest.mark.parametrize(
    ("body", "expected"),
    MALFORMED_BODIES,
)
async def test_malformed_success_body(
    aresponses: MockServer, response_model: type[PurpleAirBaseModel], body: object, expected: str
) -> None:
    """A JSON body that does not fit its model raises a RequestError naming what is wrong.

    Args:
        aresponses: An aresponses server.
        response_model: A model whose response carries rows.
        body: The JSON body the server answers with.
        expected: Text the message carries.
    """
    aresponses.add("api.purpleair.com", "/v1/rows", "get", response=aiohttp.web_response.json_response(body))

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        with pytest.raises(RequestError, match="Error while parsing response from /rows") as captured:
            await api.async_request("get", "/rows", response_model)

    assert expected in str(captured.value)


@pytest.mark.parametrize("response_model", [GetSensorsResponse, GetMembersResponse])
@pytest.mark.parametrize(
    ("fields", "row"), [([], []), (["name"], ["Patio"]), (["sensor_index"], [[1]]), (["sensor_index"], [None])]
)
def test_row_without_usable_sensor_index(
    response_model: type[PurpleAirBaseModel], fields: list[str], row: list[object]
) -> None:
    """A sensor row that names no usable sensor index is a validation error.

    Args:
        response_model: A model whose response is keyed by sensor index.
        fields: The fields the response names.
        row: The one row the response holds.
    """
    with pytest.raises(ValidationError) as captured:
        response_model.model_validate({"fields": fields, "data": [row]})

    locations = [error["loc"] for error in captured.value.errors() if error["loc"][0] == "data"]
    assert locations == [("data", "sensor_index")]


TEST_READ_KEY = "EXAMPLEREADKEY"


def printed(err: BaseException) -> str:
    """Return everything a log can hold about an exception, its chained causes included."""
    return "".join(traceback.format_exception(err)) + repr(err) + repr(err.__cause__)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "body", "expected"),
    [
        (429, {"error": "RateLimitExceededError", "description": "slow down"}, "slow down"),
        (500, {}, "Internal Server Error"),
    ],
)
async def test_http_error_omits_keys(aresponses: MockServer, status: int, body: dict[str, Any], expected: str) -> None:
    """An HTTP error names the endpoint and holds neither the query nor the request headers.

    Args:
        aresponses: An aresponses server.
        status: The HTTP status the server answers with.
        body: The JSON body the server answers with.
        expected: Text the message still carries.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/sensors",
        "get",
        response=aiohttp.web_response.json_response(body, status=status),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        with pytest.raises(RequestError) as captured:
            await api.sensors.async_get_sensors(["name"], read_keys=[TEST_READ_KEY])

    assert "https://api.purpleair.com/v1/sensors" in str(captured.value)
    assert expected in str(captured.value)
    assert isinstance(captured.value.__cause__, aiohttp.ClientError)
    assert TEST_READ_KEY not in printed(captured.value)
    assert TEST_API_KEY not in printed(captured.value)


REQUEST_URL = URL("https://api.purpleair.com/v1/sensors").with_query(read_keys=TEST_READ_KEY)
REQUEST_INFO = aiohttp.RequestInfo(
    REQUEST_URL, "GET", CIMultiDictProxy(CIMultiDict({"X-API-Key": TEST_API_KEY})), REQUEST_URL
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("error", "cause_type"),
    [
        (aiohttp.ClientResponseError(REQUEST_INFO, (), status=400, message="Bad status line"), aiohttp.ClientError),
        (aiohttp.InvalidUrlRedirectClientError(REQUEST_URL), aiohttp.ClientError),
        (aiohttp.ConnectionTimeoutError(f"Connection timeout to host {REQUEST_URL}"), TimeoutError),
    ],
)
async def test_transport_error_omits_keys(
    monkeypatch: pytest.MonkeyPatch, error: Exception, cause_type: type[Exception]
) -> None:
    """A transport error is named and chained by kind, without its request details.

    Args:
        monkeypatch: The pytest monkeypatch fixture.
        error: The exception aiohttp raises.
        cause_type: The type a caller can test the chained cause for.
    """

    def boom(*_args: object, **_kwargs: object) -> object:
        raise error

    monkeypatch.setattr(aiohttp.ClientSession, "request", boom)

    api = API(TEST_API_KEY)
    with pytest.raises(RequestError) as captured:
        await api.async_request("get", f"/sensors/1?read_key={TEST_READ_KEY}", GetKeysResponse)

    assert type(error).__name__ in str(captured.value)
    assert isinstance(captured.value.__cause__, cause_type)
    assert captured.value.__context__ is None
    assert TEST_READ_KEY not in printed(captured.value)
    assert TEST_API_KEY not in printed(captured.value)


@pytest.mark.asyncio
@pytest.mark.parametrize("body", ["not json", "{}"])
async def test_endpoint_query_omitted(aresponses: MockServer, caplog: pytest.LogCaptureFixture, body: str) -> None:
    """A query the caller put in the endpoint stays out of the message and the log.

    Args:
        aresponses: An aresponses server.
        caplog: The pytest log capture fixture.
        body: The unusable body the server answers with.
    """
    aresponses.add("api.purpleair.com", "/v1/sensors/1", "get", response=aiohttp.web_response.Response(text=body))

    caplog.set_level("DEBUG")
    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        with pytest.raises(RequestError) as captured:
            await api.async_request("get", f"/sensors/1?read_key={TEST_READ_KEY}", GetKeysResponse)

    assert "/sensors/1" in str(captured.value)
    assert TEST_READ_KEY not in printed(captured.value)
    assert not [
        record for record in caplog.records if TEST_READ_KEY in record.getMessage() and "purpleair" in record.name
    ]


@pytest.mark.asyncio
async def test_rejected_request_keeps_no_input() -> None:
    """A rejected parameter set leaves its values out of the exception and everything linked to it."""
    api = API(TEST_API_KEY)
    with pytest.raises(InvalidRequestError) as captured:
        await api.sensors.async_get_sensors(["name"], nw_latitude=1.0, read_keys=[TEST_READ_KEY])

    assert "bounding box" in str(captured.value)
    assert all(isinstance(arg, str) for arg in captured.value.args)
    assert captured.value.__cause__ is None
    assert captured.value.__context__ is None


@pytest.mark.parametrize(
    "request_model",
    [CreateMemberRequest, GetSensorHistoryRequest, GetSensorRequest, GetSensorsRequest],
)
def test_rejected_request_omits_values(request_model: type[PurpleAirBaseModel]) -> None:
    """A rejected parameter set is described without the values it held.

    Args:
        request_model: A request model that takes a Read Key or an owner's email address.
    """
    params = {"fields": ["name"], "nwlat": 1.0, "read_key": [TEST_READ_KEY], "owner_email": "a@example.com"}
    with pytest.raises(ValidationError) as captured:
        request_model.model_validate(params)

    assert "input_value" not in str(captured.value)


@pytest.mark.asyncio
@pytest.mark.parametrize("use_session", [True, False])
async def test_check_api_key(aresponses: MockServer, use_session: bool) -> None:
    """Test the GET /keys endpoint.

    Args:
        aresponses: An aresponses server.
        use_session: Whether an existing aiohttp ClientSession should be used.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/keys",
        "get",
        response=aiohttp.web_response.json_response(json.loads(load_fixture("get_keys_response.json")), status=200),
    )

    if use_session:
        async with aiohttp.ClientSession() as session:
            api = API(TEST_API_KEY, session=session)
    else:
        api = API(TEST_API_KEY)

    response = await api.keys.async_check_api_key()
    assert isinstance(response, GetKeysResponse)
    assert response.api_key_type == ApiKeyType.READ
    assert response.api_version == "V1.0.11-0.0.41"
    assert response.timestamp_utc == datetime(2022, 10, 27, 18, 25, 41, tzinfo=UTC)

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_check_api_key_validation_error(aresponses: MockServer) -> None:
    """Test the GET /keys endpoint, returning a validation error.

    Args:
        aresponses: An aresponses server.
    """
    raw_response: Any = json.loads(load_fixture("get_keys_response.json"))
    raw_response["api_key_type"] = "FAKE"

    aresponses.add(
        "api.purpleair.com",
        "/v1/keys",
        "get",
        response=aiohttp.web_response.json_response(raw_response, status=200),
    )

    async with aiohttp.ClientSession() as session:
        with pytest.raises(RequestError) as err:
            api = API(TEST_API_KEY, session=session)
            _ = await api.keys.async_check_api_key()
        assert "FAKE is an unknown API key type" in str(err.value)

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_async_request_non_json_body(aresponses: MockServer) -> None:
    """A 2xx response with a non-JSON body raises RequestError, not a raw JSONDecodeError.

    Args:
        aresponses: An aresponses server.
    """
    aresponses.add(
        "api.purpleair.com",
        "/v1/keys",
        "get",
        response=aiohttp.web_response.Response(status=200, text="<html>not json</html>", content_type="text/html"),
    )

    async with aiohttp.ClientSession() as session:
        api = API(TEST_API_KEY, session=session)
        with pytest.raises(RequestError) as err:
            await api.async_request("get", "/keys", GetKeysResponse)
        assert "Non-JSON response" in str(err.value)

    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_async_request_wraps_connection_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A transport-level ClientError is surfaced as a RequestError.

    Args:
        monkeypatch: The pytest monkeypatch fixture.
    """

    def boom(*_args: object, **_kwargs: object) -> object:
        raise aiohttp.ClientConnectionError("no route to host")

    monkeypatch.setattr(aiohttp.ClientSession, "request", boom)

    api = API(TEST_API_KEY)
    with pytest.raises(RequestError) as err:
        await api.async_request("get", "/keys", GetKeysResponse)
    assert "HTTP error requesting" in str(err.value)


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [200, 500])
async def test_async_request_closes_only_its_own_session(
    aresponses: MockServer, monkeypatch: pytest.MonkeyPatch, status: int
) -> None:
    """A session the library opens is closed, and one the caller passes stays open.

    Args:
        aresponses: An aresponses server.
        monkeypatch: The pytest monkeypatch fixture.
        status: The HTTP status to respond with, covering a success and a failure.
    """
    opened: list[aiohttp.ClientSession] = []

    def open_session(**kwargs: Any) -> aiohttp.ClientSession:
        session = aiohttp.ClientSession(**kwargs)
        opened.append(session)
        return session

    monkeypatch.setattr("ptr727_aiopurpleair.api.ClientSession", open_session)

    async def send(api: API) -> None:
        aresponses.add(
            "api.purpleair.com",
            "/v1/keys",
            "get",
            response=aiohttp.web_response.Response(status=status, text=load_fixture("get_keys_response.json")),
        )
        if status == 200:
            await api.async_request("get", "/keys", GetKeysResponse)
        else:
            with pytest.raises(RequestError):
                await api.async_request("get", "/keys", GetKeysResponse)

    await send(API(TEST_API_KEY))
    assert len(opened) == 1
    assert opened[0].closed

    async with aiohttp.ClientSession() as session:
        await send(API(TEST_API_KEY, session=session))
        assert not session.closed
    assert len(opened) == 1

    aresponses.assert_plan_strictly_followed()


def test_get_map_url() -> None:
    """Test getting the map URL for a sensor index."""
    api = API(TEST_API_KEY)
    map_url = api.get_map_url(12345)
    assert map_url == "https://map.purpleair.com/1/mAQI/a10/p604800/cC0?select=12345"
