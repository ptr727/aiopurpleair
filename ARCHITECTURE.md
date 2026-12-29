# Architecture

How this library is built and what governs its API surface. The operational half (how to run the checks, the runbooks, and the local rule extensions) is in [`OPERATIONS.md`](./OPERATIONS.md).

## Module Layout

The library is src-layout under [`src/ptr727_aiopurpleair/`](./src/ptr727_aiopurpleair/).

- [`api.py`](./src/ptr727_aiopurpleair/api.py) is the client entry point and owns the `aiohttp` session and request plumbing.
- [`endpoints/`](./src/ptr727_aiopurpleair/endpoints/) holds one caller per endpoint family: `keys`, `sensors`, `groups`, and `organizations`.
- [`models/`](./src/ptr727_aiopurpleair/models/) holds the Pydantic response models, one module per endpoint family, with the shared validator helpers in [`helpers/`](./src/ptr727_aiopurpleair/helpers/).
- [`const.py`](./src/ptr727_aiopurpleair/const.py) holds `SENSOR_FIELDS`, the requestable field catalog.
- [`errors.py`](./src/ptr727_aiopurpleair/errors.py) holds the typed exception hierarchy and `ERROR_CODE_MAP`.
- [`_version.py`](./src/ptr727_aiopurpleair/_version.py) carries a placeholder the release build rewrites on the runner. See [`OPERATIONS.md`](./OPERATIONS.md) "Release and Versioning Facts".

## The API Spec Is Generated, and It Is the Source of Truth

PurpleAir publishes no OpenAPI or Swagger spec. Its docs at <https://api.purpleair.com/> are generated with [apiDoc](https://apidocjs.com/), which serves machine-readable data at `/api_data.js` and `/api_project.js`. [`docs/purpleair-openapi.yaml`](./docs/purpleair-openapi.yaml) is reconstructed from that data by [`scripts/generate_openapi.py`](./scripts/generate_openapi.py) and is the source of truth for the API surface this library targets.

**Do not hand-edit the spec, because it is generated.** [`OPERATIONS.md`](./OPERATIONS.md) "Regenerate the API Spec" holds the command and when to run it.

**The version comes from the changelog, not the metadata.** apiDoc's build version (`api_project.js` `version`) lags the real REST API version, which is published only as a changelog in the `welcome` doc block. The script takes the real version as the highest semver in that changelog and records the build version in the spec description. Trust the changelog version.

## Validating the Code Against the Spec

Do this when adding or changing an endpoint, a response model, a sensor field, or an error class.

- **Endpoints** in [`api.py`](./src/ptr727_aiopurpleair/api.py) and [`endpoints/`](./src/ptr727_aiopurpleair/endpoints/) must map to a spec `paths` entry, path plus method. An endpoint the spec lacks is API drift: regenerate first rather than inventing it.
- **`SENSOR_FIELDS`** in [`const.py`](./src/ptr727_aiopurpleair/const.py) is the **requestable** `fields` catalog and must be a subset of the live API's accepted values. The spec's `components.schemas.SensorDataFields` mixes requestable fields with **response-only** ones, which are `stats`, `stats_a`, and `stats_b`. The API returns those in the sensor payload, and `SensorModel` parses them. It **rejects** them as `fields` values with `InvalidFieldValueError`, so they must **not** appear in `SENSOR_FIELDS`. The live full-catalog test (`test_live_sensors_parse_with_full_field_catalog`) is the guard: it requests every `SENSOR_FIELDS` entry, so an unrequestable field fails it.
- **The response models keep the columnar `fields` key**, although the spec no longer lists it. The sensors, group-members, and history JSON responses return their rows in `data`, with `fields` naming each column. The apiDoc stopped listing `fields` under these success responses after API 1.2.0, and by 1.2.3. The sensors and group-members listings lost `location_types`, `channel_states`, and `channel_flags` at the same time. The live API still returns `fields` in all three responses, and the apiDoc's `data` description still says the rows are described by the `fields` array. So the omission is upstream documentation drift rather than an API change. Do not drop `fields` from a model on the spec's word alone. Check a live response first.
- **The exception classes and `ERROR_CODE_MAP`** in [`errors.py`](./src/ptr727_aiopurpleair/errors.py) track the spec's `components.schemas.Error` `error` enum, **plus** the codes that enum omits. The enum omits the API-key, API-disabled, project-archived, token, payment, rate-limit, HTTPS, and data-initializing codes. It also omits the JSON-payload, request-URL, and unsupported-method codes, the last added in API 1.2.1. Keep both, because the spec enum is a documented subset rather than the full set the API returns.

## Coverage

All 11 paths of the reconstructed spec ([`docs/purpleair-openapi.yaml`](./docs/purpleair-openapi.yaml)) are implemented, and the mocked suite covers every response shape. The opt-in live suite in [`tests/test_live_api.py`](./tests/test_live_api.py) verifies most of them against production. It covers keys, organization, and sensors (list, single, history JSON and CSV). From the Groups API it covers group create, list, and delete, member add and remove, members data, and single member. Group detail (`GET /groups/{group_id}`) and member history CSV have no live test yet, so only the mocked suite covers them.

Group create and member-add are eventually consistent, so a just-created group can 404 the member endpoint for roughly 10 seconds. Live capture polls until the group settles.
