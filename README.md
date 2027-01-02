# aiopurpleair <!-- omit from toc -->

Async Python client library for the PurpleAir air-quality sensor API.

## Build and Distribution <!-- omit from toc -->

- **Source Code**: [GitHub][github-link], for source code, issues, and CI/CD pipelines.
- **Releases**: [GitHub Releases][releases-link] - Version tagged source code and build artifacts.
- **PyPI Packages**: [PyPI][pypi-link] - Python library published to PyPI.org as `ptr727-aiopurpleair`.

### Build Status <!-- omit from toc -->

[![Build Status][buildstatus-shield]][actions-link]\
[![Last Commit][lastcommit-shield]][commits-link]\
[![Coverage][coverage-shield]][coverage-link]

### Releases <!-- omit from toc -->

A release is cut when an automated dependency or code-generation update reaches `main`, or on demand, since a human merge publishes nothing.

[![GitHub Release][releaseversion-shield]][releases-link]\
[![GitHub Pre-Release][prereleaseversion-shield]][releases-link]\
[![PyPI Release][pypireleaseversion-shield]][pypi-link]

### Release Notes <!-- omit from toc -->

**Version 2.0**:

- ⚠️ The import package is now `ptr727_aiopurpleair`, renamed from `aiopurpleair`. Update every `import aiopurpleair` and `from aiopurpleair import ...`. The PyPI name stays `ptr727-aiopurpleair`.
- ⚠️ The logger is now `ptr727_aiopurpleair`, following the package name.
- The library no longer shares a package directory with the original `aiopurpleair` distribution, so both can be installed together. Upgrading from 1.0 beside the original removes the files they shared, so reinstall the original afterwards. See [Release History][history].
- A history request that PurpleAir ends early now raises for CSV too, rather than returning part of the data.

**Version 1.0**:

- Initial release of the library published as `ptr727-aiopurpleair`, and the continuation of the abandoned upstream PR [bachya/aiopurpleair#719][bachya-pr-link].
- New endpoints added:
  - Organization (`GET /v1/organization`) to get remaining API points and consumption rate.
  - Sensor history (`GET /v1/sensors/:sensor_index/history[/csv]`) as JSON or CSV.
  - Groups (`/v1/groups*`) for group and member management.
- Typed exceptions for every documented PurpleAir error code.
- Reconstructed OpenAPI spec from the upstream apiDoc data with an automated script.
- Typed timezone-aware models parse to explicit-UTC `datetime` objects.
- Updated packaging using hatchling and uv, automatic versioning using NBGV, PyPI OIDC Trusted-Publishing releases, a 100% coverage gate, and syrupy snapshot tests.
- ⚠️ API-key check moved from `api.async_check_api_key()` to `api.keys.async_check_api_key()`. Maintains association consistency alongside `api.sensors`, `api.organizations`, and `api.groups`.

See [Release History][history] for complete release notes and older versions.

## Getting Started <!-- omit from toc -->

Get started with aiopurpleair in two easy steps:

1. **Add aiopurpleair to your project**:

    ```shell
    # Add the package to your project (import name is `ptr727_aiopurpleair`)
    pip install ptr727-aiopurpleair
    ```

2. **Write some code**:

    ```python
    import asyncio

    from ptr727_aiopurpleair import API


    async def main() -> None:
        """Check an API key and fetch sensors."""
        api = API("<API_KEY>")
        keys = await api.keys.async_check_api_key()
        sensors = await api.sensors.async_get_sensors(["name", "pm2.5"])
        organization = await api.organizations.async_get_organization()


    asyncio.run(main())
    ```

## Table of Contents <!-- omit from toc -->

- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
  - [Checking an API Key](#checking-an-api-key)
  - [Getting Sensors](#getting-sensors)
  - [Getting Sensor History](#getting-sensor-history)
  - [Getting the Organization](#getting-the-organization)
  - [Working with Groups](#working-with-groups)
  - [Error Handling](#error-handling)
  - [Connection Pooling](#connection-pooling)
- [Build Artifacts](#build-artifacts)
- [API Reference](#api-reference)
- [Questions or Issues](#questions-or-issues)
- [Contributing](#contributing)
- [3rd Party Tools](#3rd-party-tools)
- [Credits](#credits)
- [License](#license)

## Overview

Full async coverage of the PurpleAir API, each method mirroring a documented endpoint:

- **Keys** - validate an API key and read its type (`GET /v1/keys`), via `api.keys.async_check_api_key()`.
- **Sensors** - one sensor, many sensors by field selection, or a distance-sorted nearby search, plus a map-URL helper (`GET /v1/sensors`, `GET /v1/sensors/{sensor_index}`), via `api.sensors`.
- **Sensor history** - historical time series for a sensor as parsed JSON or raw CSV (`GET /v1/sensors/{sensor_index}/history[/csv]`), via `api.sensors`.
- **Organization** - the account's remaining API points and consumption rate (`GET /v1/organization`), via `api.organizations`.
- **Groups** - create, list, inspect, and delete groups; add and remove member sensors; read member sensor data and member history CSV (`/v1/groups*`), via `api.groups`.
- **Typed errors** - each documented API error code maps to a specific `PurpleAirError` subclass, so callers catch a precise condition instead of parsing `str(err)`.
- Timezone-aware UTC datetimes and typed Pydantic response models, shipped with a `py.typed` marker.
- Modern packaging: hatchling, uv, automatic versioning, OIDC-published releases, and 100% test coverage.

## Installation

**Project integration**:

```shell
# Add the package to your project
pip install ptr727-aiopurpleair
```

```python
# Import the library (the import name is `ptr727_aiopurpleair`)
import ptr727_aiopurpleair
```

**Dependencies**:

Requires Python 3.13 or later, and depends on `aiohttp` and `pydantic`.

## Usage

In-depth documentation on the API is available from [PurpleAir][purpleair-api-link]. Unless otherwise noted, aiopurpleair follows the API as closely as possible.

### Checking an API Key

```python
import asyncio

from ptr727_aiopurpleair import API


async def main() -> None:
    """Check whether an API key is valid and what properties it has."""
    api = API("<API_KEY>")
    response = await api.keys.async_check_api_key()
    # >>> response.api_key_type == ApiKeyType.READ
    # >>> response.api_version == "V1.0.11-0.0.41"


asyncio.run(main())
```

### Getting Sensors

```python
import asyncio

from ptr727_aiopurpleair import API


async def main() -> None:
    """Fetch sensor data for the requested fields."""
    api = API("<API_KEY>")
    response = await api.sensors.async_get_sensors(["name", "pm2.5"])
    # >>> response.data == {131075: SensorModel(...), 131079: SensorModel(...)}


asyncio.run(main())
```

Private sensors require their per-sensor read key: pass `read_key=` to `async_get_sensor`, or `read_keys=[...]` to `async_get_sensors`. Use `async_get_nearby_sensors(fields, latitude, longitude, distance)` for a distance-sorted search, and `get_map_url(sensor_index)` for a map link.

### Getting Sensor History

Fetch a historical time series for a sensor, as parsed JSON or as raw CSV. The averaging period is in minutes (e.g. `0` for real-time, `60` for hourly, `1440` for daily):

```python
import asyncio
from datetime import UTC, datetime, timedelta

from ptr727_aiopurpleair import API


async def main() -> None:
    """Fetch a day of hourly history for a sensor."""
    api = API("<API_KEY>")
    end = datetime.now(UTC)
    start = end - timedelta(days=1)

    history = await api.sensors.async_get_sensor_history(
        131075,
        ["humidity", "temperature", "pm2.5_atm"],
        start_timestamp_utc=start,
        end_timestamp_utc=end,
        average=60,
    )
    # >>> history.data == [{"time_stamp": 1667336400, "humidity": 37, ...}, ...]

    csv = await api.sensors.async_get_sensor_history_csv(
        131075, ["pm2.5_atm"], start_timestamp_utc=start, end_timestamp_utc=end, average=60
    )
    # >>> csv.startswith("time_stamp,sensor_index,pm2.5_atm")


asyncio.run(main())
```

The history endpoint is a gated feature; if it is not enabled for your API key the call raises `ApiDisabledError`.

PurpleAir can end a history response before all its data is sent. The JSON and CSV calls then raise a `RequestError`, usually `InternalServerError`, rather than returning part of the data. PurpleAir charges no points for such a response, so retry later.

### Getting the Organization

The organization endpoint reports the account's remaining API points and consumption rate, useful for surfacing a low-points warning before queries start failing:

```python
import asyncio

from ptr727_aiopurpleair import API


async def main() -> None:
    """Fetch the organization associated with the API key."""
    api = API("<API_KEY>")
    response = await api.organizations.async_get_organization()
    # >>> response.remaining_points == 500000
    # >>> response.consumption_rate == 1234.5
    # >>> response.organization_id == "..."
    # >>> response.organization_name == "..."


asyncio.run(main())
```

### Working with Groups

Groups organize sensors for data access. Create and delete operations require a **WRITE** key; reads (list, detail, member data) use a **READ** key:

```python
import asyncio

from ptr727_aiopurpleair import API


async def main() -> None:
    """Create a group, add a member, read it back, then clean up."""
    write_api = API("<WRITE_API_KEY>")
    read_api = API("<READ_API_KEY>")

    created = await write_api.groups.async_create_group("My Sensors")
    group_id = created.group_id

    await write_api.groups.async_create_member(group_id, sensor_index=131075)

    groups = await read_api.groups.async_get_groups()
    detail = await read_api.groups.async_get_group(group_id)
    # >>> detail.members == [GroupMember(id=..., sensor_index=131075, ...)]

    members = await read_api.groups.async_get_members(group_id, ["name", "pm2.5"])
    # >>> members.data == {131075: SensorModel(...)}

    await write_api.groups.async_delete_group(group_id)


asyncio.run(main())
```

Adding a private sensor also requires its registration `owner_email`. Per-member history is available as CSV via `async_get_member_history_csv(group_id, member_id, fields, ...)`.

### Error Handling

Each documented PurpleAir API error code maps to a specific exception subclass, so callers can catch a precise condition instead of pattern-matching on `str(err)`. Every subclass derives from `PurpleAirError`:

```python
import asyncio

from ptr727_aiopurpleair import API
from ptr727_aiopurpleair.errors import InvalidApiKeyError, RateLimitExceededError


async def main() -> None:
    """Handle specific PurpleAir error conditions."""
    api = API("<API_KEY>")
    try:
        await api.sensors.async_get_sensors(["name"])
    except InvalidApiKeyError:
        ...  # the API key is missing or invalid
    except RateLimitExceededError:
        ...  # back off and retry later


asyncio.run(main())
```

The library keeps the API key and a sensor's Read Key out of its exception messages and tracebacks.

All error codes and semantics are verified against the official [PurpleAir API documentation][purpleair-api-link].

### Connection Pooling

By default a new connection is created per coroutine. Pass an existing [`aiohttp`][aiohttp-link] `ClientSession` for connection pooling:

```python
import asyncio

from aiohttp import ClientSession

from ptr727_aiopurpleair import API


async def main() -> None:
    """Reuse a session across calls."""
    async with ClientSession() as session:
        api = API("<API_KEY>", session=session)
        ...


asyncio.run(main())
```

## Build Artifacts

**Build process and artifacts**:

- **Package**: a Python wheel + sdist (`ptr727-aiopurpleair`), built with the [hatchling][hatchling-link] backend on a src-layout ([`src/ptr727_aiopurpleair/`][package-source]) and managed with [uv][uv-link].
- **Versioning**: automatic via [Nerdbank.GitVersioning][nbgv-link] from the major.minor base in [`version.json`][version] plus git height. `main` builds a clean stable `X.Y.Z`, `develop` a `X.Y.Z.dev0` prerelease. There is no manual tagging.
- **Publishing**: releases publish to PyPI over OIDC [Trusted Publishing][pypi-trusted-publishing-link] (no stored API token). A shipped-path merge to `main` by an allowlisted bot (stable), or a manual dispatch of `main` (stable) or `develop` (prerelease), cuts a release. The publish workflow run then creates a [GitHub Release][releases-link] and uploads the wheel + sdist to PyPI. A human merge never auto-cuts a release. See [`WORKFLOW.md`][workflow] for the complete CI/CD contract.

## API Reference

PurpleAir does not publish an OpenAPI/Swagger spec. This repo reconstructs one at [`docs/purpleair-openapi.yaml`][openapi-spec] from PurpleAir's [apiDoc][apidoc-link]-generated docs (which serve machine-readable `api_data.js`), using [`scripts/generate_openapi.py`][generate-openapi]. The library's endpoint, field, and error-code coverage is validated against this spec.

Regenerate it after an upstream API change:

```shell
# Live-fetch https://api.purpleair.com/api_data.js, rebuild and validate the spec
uv run --with pyyaml --with openapi-spec-validator python scripts/generate_openapi.py
```

The generator takes the API version from the docs' changelog (the apiDoc build-metadata version lags behind), validates the result, and writes `docs/purpleair-openapi.yaml`. A non-empty diff does not by itself mean the upstream API changed. [`OPERATIONS.md`][operations] names the other causes to rule out first. See [`ARCHITECTURE.md`][architecture] for how the code is validated against the spec.

**Coverage**: all 11 paths of the reconstructed spec ([`docs/purpleair-openapi.yaml`][openapi-spec]) are implemented. They are keys, sensors (list, single, and history JSON/CSV), organization, and the full Groups API. The Groups API covers group and member management, member data, and member history. The single-sensor `stats`/`stats_a`/`stats_b` blocks are returned as part of the sensor payload. They are not requestable `fields` values, so they are parsed on the response and excluded from the requestable field catalog.

## Questions or Issues

- **Bug reports**:
  - This repository takes bug reports only. See [`CONTRIBUTING.md`][contributing] for what a report needs.
  - Check the existing [Issues][issues-link] tracker for known problems.
  - If the issue is unique and a bug, file it in [Issues][issues-link], and include all pertinent steps to reproduce the issue.

## Contributing

- **Branching workflow**:
  - Feature branch -> `develop` via **squash merge**; `develop` -> `main` via **merge commit**. Both methods are pinned in the branch rulesets.
  - CI runs on every pull request. A fork pull request runs the base-repo check and can satisfy it. Only a collaborator or one of the fleet's own bots opens a pull request, per [`CONTRIBUTING.md`][contributing].
  - Dependabot targets `main` and `develop` in parallel and auto-merges once the required check passes.
  - See [`WORKFLOW.md`][workflow] for the CI/CD contract and [`OPERATIONS.md`][operations] for the release runbooks.
- **Code style**:
  - [ruff][ruff-link], `mypy`, and `pyright`. See [`CODESTYLE.md`][codestyle] and [`.editorconfig`][editorconfig]. Everything runs through `uv run` (with `pytest` at 100% coverage and syrupy snapshots).
- **Repository setup**:
  - Settings, labels, and branch rulesets are applied and audited by a hub-hosted script rather than one carried here. See [`OPERATIONS.md`][operations] "Configuration Layout" for what this repository keeps and [`AUDIT.md`][audit] section 4 for how to run the check.

## 3rd Party Tools

The third-party tools, libraries, and actions this project depends on.

- [actionlint][actionlint-link]: GitHub Actions workflow linter.
- [aiohttp][aiohttp-link]: Async HTTP client and server for Python.
- [apiDoc][apidoc-link]: API documentation generator.
- [aresponses][aresponses-link]: Async HTTP mocking library for pytest.
- [Codecov][codecov-link]: Coverage reporting service.
- [CodeRabbit][coderabbit-link]: AI code review service.
- [coverage.py][coveragepy-link]: Code coverage tool for Python.
- [cspell][cspell-link]: Spell checker.
- [Docker][docker-link]: Container build and runtime platform.
- [editorconfig-checker][editorconfig-checker-link]: Line-ending and whitespace linter.
- [GitHub Actions][github-actions-link]: CI and automation runner.
- [GitHub CLI][github-cli-link]: Command-line client for GitHub.
- [GitHub Copilot][github-copilot-link]: AI coding assistant and code reviewer.
- [GitHub Dependabot][github-dependabot-link]: Dependency update bot.
- [hatchling][hatchling-link]: Python build backend.
- [markdownlint-cli2][markdownlint-link]: Markdown linter.
- [mypy][mypy-link]: Static type checker for Python.
- [Nerdbank.GitVersioning][nbgv-link]: Version computation from git height.
- [openapi-spec-validator][openapi-spec-validator-link]: OpenAPI specification validator for Python.
- [Paths Filter][paths-filter-link]: GitHub action that filters jobs by changed paths.
- [pre-commit][pre-commit-link]: Git hook manager.
- [Pydantic][pydantic-link]: Data validation library for Python.
- [PyPI Publish][pypi-publish-link]: GitHub action that publishes Python packages to PyPI.
- [PyPI Trusted Publishing][pypi-trusted-publishing-link]: Keyless package publishing for PyPI.
- [pyright][pyright-link]: Static type checker for Python.
- [pytest][pytest-link]: Test framework for Python.
- [pytest-asyncio][pytest-asyncio-link]: Asyncio support plugin for pytest.
- [pytest-cov][pytest-cov-link]: Coverage plugin for pytest.
- [python-dotenv][python-dotenv-link]: Dotenv file loader for Python.
- [PyYAML][pyyaml-link]: YAML parser for Python.
- [Qodo][qodo-link]: AI code review service.
- [ruff][ruff-link]: Python linter and formatter.
- [ShellCheck][shellcheck-link]: Shell script linter.
- [syrupy][syrupy-link]: Snapshot testing plugin for pytest.
- [uv][uv-link]: Python package and project manager.

## Credits

This library is an independent implementation based on the [bachya/aiopurpleair][bachya-aiopurpleair-link] PurpleAir API client by Aaron Bach ([@bachya][bachya-link]).\
It was created to be maintained independently after the upstream PR [bachya/aiopurpleair#719][bachya-pr-link] - adding organization support - was abandoned.

The original MIT copyright is retained alongside that of the current maintainer in [LICENSE][license] and [NOTICE][notice].

## License

Licensed under the [MIT License][license] and [NOTICE][notice]\
![GitHub License][license-shield]

<!-- Shields -->

[buildstatus-shield]: https://img.shields.io/github/actions/workflow/status/ptr727/aiopurpleair/test-pull-request.yml?logo=github&label=Build%20Status
[coverage-shield]: https://img.shields.io/codecov/c/github/ptr727/aiopurpleair?logo=codecov&label=Coverage
[lastcommit-shield]: https://img.shields.io/github/last-commit/ptr727/aiopurpleair?logo=github&label=Last%20Commit
[license-shield]: https://img.shields.io/github/license/ptr727/aiopurpleair?label=License
[prereleaseversion-shield]: https://img.shields.io/github/v/release/ptr727/aiopurpleair?include_prereleases&filter=*-g*&label=GitHub%20Pre-Release&logo=github
[pypireleaseversion-shield]: https://img.shields.io/pypi/v/ptr727-aiopurpleair?logo=pypi&label=PyPI%20Release
[releaseversion-shield]: https://img.shields.io/github/v/release/ptr727/aiopurpleair?logo=github&label=GitHub%20Release

<!-- Distribution -->

[actions-link]: https://github.com/ptr727/aiopurpleair/actions
[commits-link]: https://github.com/ptr727/aiopurpleair/commits/main
[github-link]: https://github.com/ptr727/aiopurpleair
[issues-link]: https://github.com/ptr727/aiopurpleair/issues
[pypi-link]: https://pypi.org/project/ptr727-aiopurpleair/
[releases-link]: https://github.com/ptr727/aiopurpleair/releases

<!-- Repo -->

[architecture]: ./ARCHITECTURE.md
[audit]: ./AUDIT.md
[codestyle]: ./CODESTYLE.md
[contributing]: ./CONTRIBUTING.md
[editorconfig]: ./.editorconfig
[generate-openapi]: ./scripts/generate_openapi.py
[history]: ./HISTORY.md
[license]: ./LICENSE
[notice]: ./NOTICE
[openapi-spec]: ./docs/purpleair-openapi.yaml
[operations]: ./OPERATIONS.md
[package-source]: ./src/ptr727_aiopurpleair/
[version]: ./version.json
[workflow]: ./WORKFLOW.md

<!-- External -->

[actionlint-link]: https://github.com/rhysd/actionlint
[aiohttp-link]: https://github.com/aio-libs/aiohttp
[apidoc-link]: https://apidocjs.com/
[aresponses-link]: https://github.com/aresponses/aresponses
[bachya-aiopurpleair-link]: https://github.com/bachya/aiopurpleair
[bachya-link]: https://github.com/bachya
[bachya-pr-link]: https://github.com/bachya/aiopurpleair/pull/719
[codecov-link]: https://about.codecov.io/
[coderabbit-link]: https://www.coderabbit.ai/
[coverage-link]: https://app.codecov.io/gh/ptr727/aiopurpleair
[coveragepy-link]: https://coverage.readthedocs.io/
[cspell-link]: https://cspell.org
[docker-link]: https://www.docker.com/
[editorconfig-checker-link]: https://github.com/editorconfig-checker/editorconfig-checker
[github-actions-link]: https://github.com/actions
[github-cli-link]: https://cli.github.com/
[github-copilot-link]: https://github.com/features/copilot
[github-dependabot-link]: https://github.com/dependabot
[hatchling-link]: https://hatch.pypa.io/latest/
[markdownlint-link]: https://github.com/DavidAnson/markdownlint-cli2
[mypy-link]: https://mypy-lang.org/
[nbgv-link]: https://github.com/dotnet/Nerdbank.GitVersioning
[openapi-spec-validator-link]: https://github.com/python-openapi/openapi-spec-validator
[paths-filter-link]: https://github.com/dorny/paths-filter
[pre-commit-link]: https://pre-commit.com/
[purpleair-api-link]: https://api.purpleair.com/#api-welcome
[pydantic-link]: https://docs.pydantic.dev/
[pypi-publish-link]: https://github.com/marketplace/actions/pypi-publish
[pypi-trusted-publishing-link]: https://docs.pypi.org/trusted-publishers/
[pyright-link]: https://github.com/microsoft/pyright
[pytest-asyncio-link]: https://github.com/pytest-dev/pytest-asyncio
[pytest-cov-link]: https://github.com/pytest-dev/pytest-cov
[pytest-link]: https://docs.pytest.org/
[python-dotenv-link]: https://github.com/theskumar/python-dotenv
[pyyaml-link]: https://pyyaml.org/
[qodo-link]: https://www.qodo.ai/
[ruff-link]: https://docs.astral.sh/ruff/
[shellcheck-link]: https://www.shellcheck.net/
[syrupy-link]: https://github.com/syrupy-project/syrupy
[uv-link]: https://docs.astral.sh/uv/
