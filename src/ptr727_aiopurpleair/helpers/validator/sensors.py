"""Define reusable Pydantic validators for sensors."""

from ptr727_aiopurpleair.const import SENSOR_FIELDS, ChannelFlag


def validate_channel_flag(value: int | None) -> ChannelFlag | None:
    """Validate the channel flag.

    Args:
        value: The integer-based interpretation of a channel flag, or None.

    Returns:
        A ChannelFlag value, or None if given None.

    Raises:
        ValueError: Raised upon an unknown channel flag.
    """
    if value is None:
        return None
    try:
        return ChannelFlag(value)
    except ValueError as err:
        raise ValueError(f"{value} is an unknown channel flag") from err


def validate_fields(value: list[str]) -> list[str]:
    """Validate sensor field names.

    Args:
        value: A list of field strings.

    Returns:
        The list, if every field is known.

    Raises:
        ValueError: An unknown field was found.
    """
    for field in value:
        if field not in SENSOR_FIELDS:
            raise ValueError(f"{field} is an unknown field")

    return value


def validate_fields_request(value: list[str]) -> str:
    """Validate sensor fields for a request payload.

    Args:
        value: A list of field strings.

    Returns:
        A comma-separate string of fields.

    Raises:
        ValueError: An invalid field was provided.
    """
    return ",".join(validate_fields(value))


def validate_latitude(value: float | None) -> float | None:
    """Validate a latitude.

    Args:
        value: An float to evaluate.

    Returns:
        The float, if valid.

    Raises:
        ValueError: Raised on an invalid latitude.
    """
    if value is None:
        return None
    if value < -90 or value > 90:
        raise ValueError(f"{value} is an invalid latitude")
    return value


def validate_longitude(value: float | None) -> float | None:
    """Validate a longitude.

    Args:
        value: An float to evaluate.

    Returns:
        The float, if valid.

    Raises:
        ValueError: Raised on an invalid longitude.
    """
    if value is None:
        return None
    if value < -180 or value > 180:
        raise ValueError(f"{value} is an invalid longitude")
    return value
