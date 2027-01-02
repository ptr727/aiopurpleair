"""Define package exceptions."""

from __future__ import annotations

import re
from typing import Any

from aiohttp import ClientResponse
from aiohttp.client_exceptions import ClientError


class PurpleAirError(Exception):
    """Define a base exception."""

    pass


class NotFoundError(PurpleAirError):
    """Define an unknown resource."""

    pass


class RequestError(PurpleAirError):
    """Define a general HTTP request error."""

    pass


class InvalidRequestError(RequestError):
    """Define an invalid request."""

    pass


class InvalidApiKeyError(RequestError):
    """Define a base exception."""

    pass


class ApiKeyTypeMismatchError(InvalidApiKeyError):
    """Define a WRITE-key-where-READ-required error (HTTP 403)."""

    pass


class ApiKeyRestrictedError(InvalidApiKeyError):
    """Define an API key restricted to a specific host/referrer (HTTP 403)."""

    pass


class ApiDisabledError(InvalidApiKeyError):
    """Define an endpoint disabled for this API key (HTTP 403)."""

    pass


class ProjectArchivedError(InvalidApiKeyError):
    """Define a project-archived error (HTTP 403)."""

    pass


class InvalidTokenError(InvalidApiKeyError):
    """Define an invalid-token error (HTTP 403)."""

    pass


class InvalidDataReadKeyError(InvalidRequestError):
    """Define a wrong per-sensor read key error (HTTP 400)."""

    pass


class InvalidFieldValueError(InvalidRequestError):
    """Define an unknown-field-requested error (HTTP 400)."""

    pass


class InvalidParameterValueError(InvalidRequestError):
    """Define a generic parameter validation failure (HTTP 400)."""

    pass


class MissingRequiredParameterError(InvalidRequestError):
    """Define a missing-required-parameter error (HTTP 400)."""

    pass


class InvalidRequestUrlError(InvalidRequestError):
    """Define an invalid-request-URL error (HTTP 400)."""

    pass


class InvalidTimestampError(InvalidRequestError):
    """Define an invalid-timestamp error (HTTP 400)."""

    pass


class InvalidTimestampSpanError(InvalidRequestError):
    """Define an invalid-timestamp-span error (HTTP 400)."""

    pass


class InvalidAverageError(InvalidRequestError):
    """Define an invalid-average error (HTTP 400)."""

    pass


class MissingFieldsParameterError(InvalidRequestError):
    """Define a missing-fields-parameter error (HTTP 400)."""

    pass


class InvalidShowValueError(InvalidRequestError):
    """Define an invalid-show-value error (HTTP 400)."""

    pass


class InvalidLocationTypeError(InvalidRequestError):
    """Define an invalid-location-type error (HTTP 400)."""

    pass


class InvalidModifiedSinceError(InvalidRequestError):
    """Define an invalid-modified-since error (HTTP 400)."""

    pass


class InvalidMaxAgeError(InvalidRequestError):
    """Define an invalid-max-age error (HTTP 400)."""

    pass


class InvalidCfError(InvalidRequestError):
    """Define an invalid-cf error (HTTP 400)."""

    pass


class InvalidBoundingBoxError(InvalidRequestError):
    """Define an invalid-bounding-box error (HTTP 400)."""

    pass


class MissingJsonPayloadError(InvalidRequestError):
    """Define a missing-JSON-payload error (HTTP 415)."""

    pass


class InvalidJsonPayloadError(InvalidRequestError):
    """Define an invalid-JSON-payload error (HTTP 400)."""

    pass


class UnsupportedRequestMethodError(InvalidRequestError):
    """Define an unsupported-HTTP-method error (HTTP 405)."""

    pass


class RequiresHttpsError(RequestError):
    """Define a requires-HTTPS error (HTTP 403)."""

    pass


class PaymentRequiredError(RequestError):
    """Define an out-of-API-points error (HTTP 402)."""

    pass


class RateLimitExceededError(RequestError):
    """Define a rate-limit-exceeded error (HTTP 429)."""

    pass


class DataInitializingError(RequestError):
    """Define a data-initializing transient error (HTTP 200)."""

    pass


class InternalServerError(RequestError):
    """Define a history-read-timeout transient error (HTTP 200)."""

    pass


class GroupNotFoundError(NotFoundError):
    """Define a group-not-found error (HTTP 404, Groups API)."""

    pass


class DuplicateGroupEntryError(InvalidRequestError):
    """Define a duplicate-group-member error (HTTP 409, Groups API)."""

    pass


class GroupContainsMembersError(InvalidRequestError):
    """Define a delete-non-empty-group error (HTTP 409, Groups API)."""

    pass


class NothingDeletedError(InvalidRequestError):
    """Define a delete-matched-nothing error (HTTP 400, Groups API)."""

    pass


class MissingIdentifierError(InvalidRequestError):
    """Define a missing-identifier error (HTTP 400, Groups API)."""

    pass


class MissingNameValueError(InvalidRequestError):
    """Define a missing-name-value error (HTTP 400, Groups API)."""

    pass


class InvalidParameterLengthError(InvalidRequestError):
    """Define an invalid-parameter-length error (HTTP 400)."""

    pass


ERROR_CODE_MAP = {
    "ApiKeyMissingError": InvalidApiKeyError,
    "ApiKeyInvalidError": InvalidApiKeyError,
    "ApiKeyTypeMismatchError": ApiKeyTypeMismatchError,
    "ApiKeyRestrictedError": ApiKeyRestrictedError,
    "ApiDisabledError": ApiDisabledError,
    "ProjectArchivedError": ProjectArchivedError,
    "InvalidTokenError": InvalidTokenError,
    "InvalidDataReadKeyError": InvalidDataReadKeyError,
    "InvalidFieldValueError": InvalidFieldValueError,
    "InvalidParameterValueError": InvalidParameterValueError,
    "MissingRequiredParameterError": MissingRequiredParameterError,
    "InvalidRequestUrlError": InvalidRequestUrlError,
    "InvalidTimestampError": InvalidTimestampError,
    "InvalidTimestampSpanError": InvalidTimestampSpanError,
    "InvalidAverageError": InvalidAverageError,
    "MissingFieldsParameterError": MissingFieldsParameterError,
    "InvalidShowValueError": InvalidShowValueError,
    "InvalidLocationTypeError": InvalidLocationTypeError,
    "InvalidModifiedSinceError": InvalidModifiedSinceError,
    "InvalidMaxAgeError": InvalidMaxAgeError,
    "InvalidCfError": InvalidCfError,
    "InvalidBoundingBoxError": InvalidBoundingBoxError,
    "MissingJsonPayloadError": MissingJsonPayloadError,
    "InvalidJsonPayloadError": InvalidJsonPayloadError,
    "UnsupportedRequestMethodError": UnsupportedRequestMethodError,
    "RequiresHttpsError": RequiresHttpsError,
    "PaymentRequiredError": PaymentRequiredError,
    "RateLimitExceededError": RateLimitExceededError,
    "DataInitializingError": DataInitializingError,
    "InternalServerError": InternalServerError,
    "NotFoundError": NotFoundError,
    "GroupNotFoundError": GroupNotFoundError,
    "DuplicateGroupEntryError": DuplicateGroupEntryError,
    "GroupContainsMembersError": GroupContainsMembersError,
    "NothingDeletedError": NothingDeletedError,
    "MissingIdentifierError": MissingIdentifierError,
    "MissingNameValueError": MissingNameValueError,
    "InvalidParameterLengthError": InvalidParameterLengthError,
}


def safe_cause(err: Exception) -> ClientError | TimeoutError:
    """Build a stand-in for a transport error that holds no request details.

    An aiohttp error can print the request URL, whose query can hold a sensor's
    Read Key. It can also keep the request headers, which hold the API key. Both
    reach a caller's log when the error is quoted or chained.

    Args:
        err: The exception aiohttp raised.

    Returns:
        A new exception that names the original's type and text without a URL query.
    """
    text = f"{type(err).__name__}: {re.sub(r'[?][^ ]*', '', str(err))}"
    return TimeoutError(text) if isinstance(err, TimeoutError) else ClientError(text)


def raise_error(resp: ClientResponse, payload: dict[str, Any], raising_err: ClientError | None) -> None:
    """Raise the appropriate error based on the response data.

    Args:
        resp: An aiohttp ClientResponse.
        payload: An API response payload.
        raising_err: The aiohttp ClientError that caused the overall issue.

    Raises:
        exc: Raised upon an HTTP error.
        RequestError: Raised when an HTTP error has no PurpleAir error payload.
    """
    url = str(resp.url).partition("?")[0]
    cause = None if raising_err is None else safe_cause(raising_err)

    if (error_code := payload.get("error")) is None:
        if cause is None:
            return
        raise RequestError(f"HTTP error querying {url}: {cause}") from cause

    exc_cls = ERROR_CODE_MAP.get(error_code, RequestError) if isinstance(error_code, str) else RequestError
    err_msg = f"Error while querying {url}: {error_code}"
    if detail := payload.get("description") or cause:
        err_msg = f"{err_msg}: {detail}"
    if cause is None:
        raise exc_cls(err_msg)
    raise exc_cls(err_msg) from cause


def raise_csv_error(path: str, text: str) -> None:
    """Raise if a CSV history response ended before all its data was sent.

    Such a response has HTTP status 200, and its last line is an error message of
    no documented format. It can also join a row that was cut off. Every data row
    starts with an integer, has a cell for each column, and names no error. A last
    line that breaks one of these rules, and is not the header, is that message.

    Args:
        path: The endpoint path, without its query.
        text: The CSV response body.

    Raises:
        exc: Raised when the last line is an error message.
    """
    lines = text.strip().splitlines()
    if not lines:
        return

    last = lines[-1]
    code = re.search(r"[A-Za-z]+Error\b", last)
    is_header = len(lines) == 1 and "time_stamp" in last
    is_row = re.match(r'"?\d+"?,', last) and last.count(",") >= lines[0].count(",")
    if code is None and (is_header or is_row):
        return

    exc_cls = ERROR_CODE_MAP.get(code[0], RequestError) if code else RequestError
    raise exc_cls(f"Incomplete CSV response from {path}: {last}")
