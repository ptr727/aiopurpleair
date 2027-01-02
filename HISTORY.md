# aiopurpleair

Async Python client library for the PurpleAir air-quality sensor API.

## Release History

- **Version 2.0**:
  - ⚠️ **Import package renamed** from `aiopurpleair` to `ptr727_aiopurpleair`. Update every `import aiopurpleair` and `from aiopurpleair import ...`. The PyPI name stays `ptr727-aiopurpleair`, and the API is otherwise unchanged.
  - ⚠️ **Logger renamed** to `ptr727_aiopurpleair`, following the package name.
  - **Installs beside the original library.** Version 1.0 and the original `aiopurpleair` distribution installed into the same `aiopurpleair` directory, so whichever was installed last overwrote the other.
  - ⚠️ **Upgrading from 1.0 where the original `aiopurpleair` is also installed** removes the files the two shared, so the original no longer imports. Reinstall the original with `pip install --force-reinstall aiopurpleair` after the upgrade.
  - **Incomplete history responses raise.** Since API 1.2.5, a history response can end early with HTTP status 200 and an error beside the data. The CSV calls returned such a response as if it were complete, with the error message as its last row. They now raise, as the JSON call already did.
  - **New `InternalServerError`**, a `RequestError` subclass for history data PurpleAir could not read in time. Such a response costs no points, so retry later.
  - **API spec regenerated** for API 1.2.5. No path or sensor field changed.
- **Version 1.0**:
  - **Initial release** of the independent, standalone library published as `ptr727-aiopurpleair`, a maintained continuation (no fork lineage) of the work from the abandoned upstream PR [bachya/aiopurpleair#719][bachya-pr-link]. Requires Python 3.13 or newer; tested on 3.13 and 3.14.
  - **New endpoints** beyond the canonical library's keys and sensors, covering all 11 documented API paths:
    - Organization (`GET /v1/organization`) - the account's remaining API points, consumption rate, and organization identity.
    - Sensor history (`GET /v1/sensors/:sensor_index/history[/csv]`) - a historical time series as parsed JSON or raw CSV.
    - Groups (`/v1/groups*`) - group create/list/inspect/delete, member add/remove, member data, and member history CSV.
  - **Consistent typed exceptions** - every documented error code maps to a specific `PurpleAirError` subclass:
    - Precise conditions (`InvalidDataReadKeyError`, `ApiKeyTypeMismatchError`, `PaymentRequiredError`, `GroupNotFoundError`, `RateLimitExceededError`, ...) replace pattern-matching on `str(err)`.
    - Subclasses are grouped under `RequestError` / `InvalidApiKeyError` / `InvalidRequestError` so callers can catch broadly or narrowly; an unrecognized code still raises `RequestError`.
  - **Reconstructed OpenAPI spec** - PurpleAir ships no machine-readable schema, so the repo regenerates one from the upstream apiDoc data with [`scripts/generate_openapi.py`](scripts/generate_openapi.py) and validates endpoint, field, and error-code coverage against it, and opt-in against the live API.
  - **Typed, timezone-aware models** - typed Pydantic response models (with a `py.typed` marker); timestamps parse to explicit-UTC `datetime` objects rather than naive ones.
  - **Modern packaging** - built with hatchling and managed with uv on a src-layout. Versioning is automated with NBGV (no manual tags), and PyPI releases use OIDC Trusted-Publishing. Tests hold a 100% coverage gate and use syrupy snapshots. The import package was `aiopurpleair` until version 2.0.
  - ⚠️ The API-key check moved from the top-level `api.async_check_api_key()` to the grouped `api.keys.async_check_api_key()`, for consistency with `api.sensors` / `api.organizations` / `api.groups`. Update callers to the new path.

[bachya-pr-link]: https://github.com/bachya/aiopurpleair/pull/719
