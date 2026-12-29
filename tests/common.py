"""Define common test utilities."""

from __future__ import annotations

import os
from typing import Protocol

from aiohttp import web

TEST_API_KEY = "abcde12345"


class Exchange(Protocol):
    """The part of an untyped ``aresponses`` history entry these tests read."""

    request: web.Request


class MockServer(Protocol):
    """The part of the untyped ``aresponses`` fixture these tests call."""

    history: list[Exchange]

    def add(self, host_pattern: str, path_pattern: str, method_pattern: str, *, response: web.StreamResponse) -> None:
        """Queue a response for a matching request."""

    def assert_plan_strictly_followed(self) -> None:
        """Fail unless every queued response was requested, in order."""


def load_fixture(filename: str) -> str:
    """Load a fixture.

    Args:
        filename: The filename of the fixtures/ file to load.

    Returns:
        A string containing the contents of the file.
    """
    path = os.path.join(os.path.dirname(__file__), "fixtures", filename)
    with open(path, encoding="utf-8") as fptr:
        return fptr.read()
