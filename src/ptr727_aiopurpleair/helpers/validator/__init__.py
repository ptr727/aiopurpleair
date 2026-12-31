"""Define Pydantic validator helpers."""

from datetime import UTC, datetime


def validate_timestamp(value: int) -> datetime:
    """Validate a timestamp.

    Args:
        value: An integer (epoch datetime) to evaluate.

    Returns:
        A parsed timezone-aware datetime (UTC).

    Raises:
        ValueError: Raised on a value that is not a timestamp in range.
    """
    # Returning a tz-aware datetime is required by downstream consumers like
    # Home Assistant's SensorEntity (TIMESTAMP device class), which forces
    # the entity state to "unavailable" when given a naive datetime.
    try:
        return datetime.fromtimestamp(value, tz=UTC)
    except (OSError, OverflowError, TypeError) as err:
        raise ValueError(f"{value} is an invalid timestamp") from err


def validate_optional_timestamp(value: int | None) -> datetime | None:
    """Validate a timestamp that the API may send as null.

    Args:
        value: An integer (epoch datetime) to evaluate, or None.

    Returns:
        A parsed timezone-aware datetime (UTC), or None if given None.

    Raises:
        ValueError: Raised on a value that is not a timestamp in range.
    """
    return None if value is None else validate_timestamp(value)
