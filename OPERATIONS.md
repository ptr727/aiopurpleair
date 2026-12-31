# Operations

How this repository is run: the checks to run before pushing, the runbooks for the tasks that recur, and the local rule extensions that apply here on top of the carried fleet rules in [`GOVERNANCE.md`](./GOVERNANCE.md).

This library began as the `feat/organization-endpoint-and-error-codes` branch of a fork of [bachya/aiopurpleair](https://github.com/bachya/aiopurpleair) by Aaron Bach. Those additions were proposed upstream and later abandoned, and the library is now independently maintained here. It is MIT-licensed with dual copyright (original (c) 2024 Aaron Bach, current (c) 2026 Pieter Viljoen), retained in [LICENSE](./LICENSE) and [NOTICE](./NOTICE). The primary consumer is the [`homeassistant-purpleair`](https://github.com/ptr727/homeassistant-purpleair) HACS integration.

## Local Verification

Run the full gate set before pushing. `ruff` alone covers neither `mypy` nor `pyright`, and both are CI gates.

```sh
uv run ruff check              # lint
uv run ruff format --check     # format verify
uv run mypy                    # strict: src, tests, scripts
uv run pyright                 # strict: src, tests, scripts
uv run pytest                  # tests, with a 100% coverage gate
```

**A pre-commit hook runs on every commit.** [`.pre-commit-config.yaml`](./.pre-commit-config.yaml) runs `uv run ruff check --fix` and `uv run ruff format` on staged Python files. Where any Python file is staged, it also runs `uv run mypy` and `uv run pyright` over their configured targets, each once for Linux, macOS, and Windows. CI runs the same two type gates on Linux. The hook also runs the fleet's prose gate and its EOL configuration check. The prose gate reads the staged lines against `HEAD`. The EOL check compares `.editorconfig` with `.gitattributes`, and reads no other file's line endings. Install the runner with `uv tool install pre-commit` once per host. Enable the hook once per clone with `python3 hub_fetch_run.py scripts/enable_hooks.py`. A linked worktree runs its base clone's hook, so it needs no install of its own.

**The doc gates are fetched rather than vendored.** [`hub_fetch_run.py`](./hub_fetch_run.py) at the repository root fetches a hub script fresh from `ptr727/ProjectTemplate`'s `main` and runs it through `uv`. It is the hub's `catalog/snippets/hub_fetch_run.py` copied byte for byte, so ruff excludes it and a resync replaces it whole. A fetch failure fails the commit rather than skipping the gate. **The fetched copy is the hub's `main`, not the copy CI runs.** CI resolves each gate at the hub commit the `validate` job's `uses:` line in [`test-pull-request.yml`](./.github/workflows/test-pull-request.yml) pins. So a gate change on the hub's `main` can reach the hook before it reaches CI.

The docs gate is the `lint` job in the hub's `validate-task.yml`, which this repository reaches by pin from [`test-pull-request.yml`](./.github/workflows/test-pull-request.yml) rather than carrying. Its doc-lint block runs `markdownlint` over all `*.md`, `cspell` over `README.md` and `HISTORY.md`, `editorconfig-checker` over the tree, and `actionlint`. The job also runs the prose gate and the repo gate. Its `Check shell scripts step` (`shellcheck` plus `shfmt -d`) finds its own targets and no-ops while the tree carries no shell script.

**Run every check locally rather than deferring one to CI because a tool is not installed.** The VS Code Lint tasks in [`.vscode/tasks.json`](./.vscode/tasks.json) run the doc linters, the prose gate, and the EOL check, and `Lint: All` runs them in order. `Lint: EOL` runs only the repo gate's `eol` check, so run the full repo gate with the last command below. Each doc linter runs through the hub's `scripts/docker_lint.py`, fetched by the same helper. It copies the tracked and unignored files into a snapshot and mounts it read-only, with networking off. So `.venv/`, the tool caches, and `.env.test` never reach a linter, in a worktree or a full clone alike. The same commands run from a shell at the repository's top level:

```sh
uv run --no-project python hub_fetch_run.py scripts/docker_lint.py                        # every doc linter
uv run --no-project python hub_fetch_run.py scripts/docker_lint.py --linter markdownlint  # one, by name
uv run --no-project python hub_fetch_run.py .github/actions/prose-gate/prose_lint.py .    # prose gate, whole repo
uv run --no-project python hub_fetch_run.py .github/actions/repo-gate/repo_gate.py        # repo gate
```

**These are the same tools, not the same builds.** The wrapper pulls each image at `:latest`. CI reaches `markdownlint`, `cspell`, and `actionlint` through SHA-pinned GitHub Actions, and only `editorconfig-checker` is Docker on both sides. So a finding CI does not raise may be version drift rather than a defect. `.editorconfig-checker.json` still declares an `Exclude` for `.venv/` and the tool caches. A raw `editorconfig-checker` run in a linked worktree reads no `.gitignore` and walks them otherwise.

**The prose gate is diff-scoped in CI.** It reports only the lines a diff touches, and it reads each touched line whole. So an old violation on a line you edited fails the gate even where your own text is clean. CI diffs against the pull request's base, while the hook diffs one commit against `HEAD`. Before pushing, run it over the whole branch against the merge-base with the target branch. Change `origin/develop` to `origin/main` for a promotion pull request. The `&&` runs the gate only once a merge-base is found, since an empty one would scan the whole tree. The block is POSIX shell, so on Windows run it from Git Bash or WSL2 rather than PowerShell:

```sh
git fetch origin
base="$(git merge-base origin/develop HEAD)" && uv run --no-project python hub_fetch_run.py .github/actions/prose-gate/prose_lint.py --diff "$base" -- .
```

**The repo gate needs no base.** Its `sha-pin` check resolves this repository's hub pins through an authenticated `gh`, and reads every other pin for shape only. Without `gh`, offline, or in a clone of a fork, it resolves none of them and still passes. Read its closing note before trusting a clean run, since a note reporting 0 resolved proves only that each pin is SHA-shaped.

### Live API Validation

The default suite is fully mocked (aresponses + syrupy) and hits no network. [`tests/test_live_api.py`](./tests/test_live_api.py) is an **opt-in** layer that exercises the client against the real PurpleAir API with real credentials. It validates that the modeled fields, error codes, and organization endpoint still match production, including edge cases the mocks cannot prove, such as an overdrawn account returning a negative `remaining_points`. It is deselected by default and never runs in CI.

- **Credentials live in a dotenv file of real keys** that is `chmod 600` and **never committed or echoed**. [`.env.test.example`](./.env.test.example) is the tracked template, so copy it and fill in real values. The recommended location is the host-scoped `~/.secrets/aiopurpleair_live_test.env`, per [`GOVERNANCE.md`](./GOVERNANCE.md) "Repo-Scoped Secrets". Every checkout and task worktree on the host finds it there. The loader reads the path in `AIOPURPLEAIR_TEST_ENV` when that is set. Otherwise it reads the first that exists of a gitignored `.env.test` at the repository root and the host file, and it never merges the two. A live run stops at collection when the named path does not exist, or when the file it chose cannot be read. Keys must never appear in output, so parametrized tests use positional ids (`key1`, `key2`) rather than the raw key.
- **Run it** with both the env flag and credentials present, or every live test skips:

  ```sh
  AIOPURPLEAIR_LIVE_TESTS=1 uv run pytest -m live --no-cov -v
  ```

  Use `--no-cov` because this layer deliberately does not drive the 100% coverage gate, which is the mocked suite's job. Omitting the flag or the file leaves the default `uv run pytest` unchanged.
- **What it checks**: Each configured READ key validates via `check_api_key`. The organization endpoint parses for each account, asserting only field *types*, since `remaining_points` may legitimately be negative. Each owned sensor parses when **every** `SENSOR_FIELDS` entry is requested. It does so through both the single-sensor endpoint and the columnar `GET /sensors` list, so a clean parse proves the catalog against each. Sensor history JSON and CSV parse. The test tries each key, since history is gated per key, and skips if it is disabled for all. A self-cleaning groups round-trip creates a group with the WRITE key, lists it with the same-account READ key, and always deletes it. Writes use `PURPLEAIR_API_KEY_WRITE`. When adding an endpoint or field, extend this file so real data exercises it.

## Runbooks

### Add a Feature or Fix a Bug

Feature branch from `develop`, then code plus tests, then `uv run ruff format` and `uv run ruff check --fix`, then `uv run mypy` and `uv run pyright`, then `uv run pytest`. Then open a pull request against `develop` with a descriptive title.

### Cut a Stable Release

Merge `develop -> main` with a merge commit, then **dispatch the publisher on `main`**. The promotion merge itself publishes nothing, because a human merge never auto-cuts a release, so the release is a separate and deliberate step. The one path that publishes without a dispatch is a shipped-path merge to `main` made by an **allowlisted** bot, meaning `ptr727-codegen[bot]` or `dependabot[bot]`.

### Cut a Prerelease

Dispatch the publisher on `develop`, which builds a `.dev0` prerelease. Pushes to `develop` reach no publish trigger at all, so a prerelease is always deliberate.

**Never manually create a GitHub release or a tag.** The pipeline owns this end to end.

### Regenerate the API Spec

Run this whenever the upstream API may have changed. See [`ARCHITECTURE.md`](./ARCHITECTURE.md) for what the spec governs and how the code is validated against it.

```sh
uv run --with pyyaml --with openapi-spec-validator python scripts/generate_openapi.py
```

That is a live fetch, and it writes and validates `docs/purpleair-openapi.yaml`. Pass `--data` and `--project` to run offline from cached `api_data.js` and `api_project.js`. Commit the regenerated spec. A non-empty diff can come from a change to the generator, from cached inputs that differ from the live data, or from upstream. An upstream change can be to the API or only to its documentation. So rule out a generator change and stale cached inputs, then check a live response before changing a model. [`ARCHITECTURE.md`](./ARCHITECTURE.md) "Validating the Code Against the Spec" records a case where the documentation alone changed.

### Close an Issue From a Pull Request

**Put issue-closing keywords (`Closes #N`) in the `develop -> main` promotion pull request, not in the feature or `develop` one.** GitHub auto-closes an issue only from the pull request, or commit, that merges to the default branch, which is `main`. A `Closes #N` that merges only to `develop` never fires on promotion and leaves the issue open. Tag the promotion pull request's description, or close the issue by hand once the fix reaches `main`.

### Add a Dependabot Ecosystem

Edit [`.github/dependabot.yml`](./.github/dependabot.yml). Each ecosystem is listed twice, once per target branch.

## Backup and Recovery

The repository is the artifact, and GitHub holds the only copy that matters. Published PyPI releases are immutable and cannot be re-pushed at the same version, so a bad release is superseded by the next patch rather than replaced. See "Release and Versioning Facts" below for why `uv.lock` sits in the publish paths filter.

The live-test credentials file is the one piece of local state that is not recoverable from the repository. That is `~/.secrets/aiopurpleair_live_test.env` or a gitignored `.env.test`, per "Live API Validation" above. It holds real PurpleAir API keys and is re-created from [`.env.test.example`](./.env.test.example) plus the keys held in the maintainer's password manager.

## Logs and Debugging

CI logs are the primary record: the PR gate in [`test-pull-request.yml`](./.github/workflows/test-pull-request.yml) and the publisher in [`publish-release.yml`](./.github/workflows/publish-release.yml). Coverage reports upload to Codecov, best-effort and `continue-on-error`, so a Codecov outage never reds a PR.

The library logs one thing: each JSON response body it parses, at `DEBUG` on the `ptr727_aiopurpleair` logger. The body can hold a private sensor's data, so treat that log as sensitive. Failures are not logged. They raise typed exceptions from [`errors.py`](./src/ptr727_aiopurpleair/errors.py), so a consumer's own logger sees the failure with the API's error code preserved. When debugging a live-API mismatch, turn that logger on or run the opt-in live layer above with `-v`. Do not add logging to the shipped surface.

## Tool Usage

The toolchain is entirely `uv run` (ruff, mypy, pyright, pytest), which behaves identically on every OS. The VS Code tasks in [`.vscode/tasks.json`](./.vscode/tasks.json) wrap the same `uv run` commands, and the Lint tasks run the doc gates described in "Local Verification" above.

Snapshot tests use [syrupy](https://github.com/syrupy-project/syrupy). Regenerate them with `uv run pytest --snapshot-update` only when a response model changes intentionally, and review the snapshot diff like any other code.

## Configuration Layout

- **This repository carries no repository-configuration payloads.** The hub owns the branch rulesets implementing the merge methods and promotion rules in [`GOVERNANCE.md`](./GOVERNANCE.md) "Branching Model". It also owns the fleet label set and the general repository settings listed in [`WORKFLOW.md`](./WORKFLOW.md) section 6. The hub-hosted `repo-config/configure.sh` applies and checks them all against the hub's own payloads. Running `repo-config/configure.sh check ptr727/aiopurpleair release` from a hub checkout is the whole of it. That checkout is at `main`, or at `develop` per [`AUDIT.md`](./AUDIT.md) section 4. So there is no local copy to keep in step and none to drift. Do not restate the ruleset details here or reintroduce a payload directory.
- **The `pypi` deployment environment is checked but never applied.** The hub's script asserts it against the `environments` block the fleet registry declares for this repository, so a hand-added branch or a changed policy reads as drift. What it will not do is write one: `apply` carries no environment write at all, which is the hub's choice about what the script owns. So the environment is created by hand once and verified by the tool thereafter. That hand step is small here, because publishing is keyless OIDC and this environment holds no secret and no variable, so its existence and its branch policy are the whole of its contribution to the gate. [`AUDIT.md`](./AUDIT.md) section 4 records the expected values.
- **Bot identity.** The merge bot is the `ptr727-codegen[bot]` App. Its repository secrets are `CODEGEN_APP_CLIENT_ID` (the App's Client ID) and `CODEGEN_APP_PRIVATE_KEY` (the App's private key, PEM contents). These are required in **both** the Actions and Dependabot secret stores, because a Dependabot-triggered run reads the Dependabot store rather than Actions secrets, and the merge bot acts on Dependabot PRs.
- `CODECOV_TOKEN` is the Codecov upload token the pytest matrix uses, required in **both** the Actions and Dependabot stores for the same reason the App credentials are: a Dependabot-triggered run reads the Dependabot store, so without that copy the coverage upload fails on every bot pull request. The step logs it and does not red the run, so the loss shows in the log rather than in the check result. The fleet registry declares it **required** for this repository, so it is configured rather than omitted. The upload step is separately `continue-on-error`, which means a Codecov outage degrades reporting instead of reddening a pull request. Required to configure and best-effort at run time are two different statements, and both hold.
- The App authors the auto-merges. [`merge-bot-pull-request.yml`](./.github/workflows/merge-bot-pull-request.yml) is a thin caller and the job graph is the hub's `merge-bot-task.yml`, so the token is minted there rather than here and this repository passes only the two App secrets. The built-in `GITHUB_TOKEN` will not do: its merge commits do not trigger the downstream `publish-release` push, and on a Dependabot PR it is read-only. Any workflow needing an App token generates one with `actions/create-github-app-token`, never a hard-coded value or a PAT.
- **PyPI publishing is keyless OIDC Trusted Publishing, so there is no API token.** Registration is on PyPI as a trusted publisher for this repository plus workflow, alongside a `pypi` deployment environment restricted to `main` and `develop`.
- With no "Require approvals" on `develop` or `main`, bot PRs auto-merge as soon as the required check is green. If approvals are ever turned on, both `ptr727-codegen[bot]` and `dependabot[bot]` need to be on the bypass list.
- **Local credentials on disk** are limited to the live-test credentials file, covered under "Backup and Recovery" above.

## Local Rule Extensions

Rules that apply in this repository on top of the carried fleet rules. Each one is here because it is specific to this library, not because it disagrees with the fleet.

### Supported Platforms

Development runs cross-platform on Linux, macOS, and Windows, which is the fleet default in [`GOVERNANCE.md`](./GOVERNANCE.md) "Supported Development Platforms" rather than a narrowing. The `uv run` toolchain behaves identically on every OS and the dev loop has no shell scripts. The consuming [`homeassistant-purpleair`](https://github.com/ptr727/homeassistant-purpleair) integration is Linux-only because Home Assistant Core does not run natively on Windows, and that constraint does not apply to this library.

### Release and Versioning Facts

The version is derived by [Nerdbank.GitVersioning](https://github.com/dotnet/Nerdbank.GitVersioning) (NBGV) from [`version.json`](./version.json) and git history, so nothing in the committed working tree carries the real version number.

- [`version.json`](./version.json) holds the SemVer major.minor base, the `publicReleaseRefSpec` regex matching `^refs/heads/main$`, and `versionHeightOffset: -1`. NBGV takes the git commit height plus that offset as the patch component, so the patch is the height minus one. On any ref not matching `publicReleaseRefSpec` NBGV appends a `-g{sha}` prerelease segment. So `main` produces clean SemVer such as `X.Y.Z`, and `develop` produces prereleases such as `X.Y.Z-g{sha}`.
- Bump the base `version` field manually only when opening a new major or minor series. NBGV handles the patch component automatically.
- [`src/ptr727_aiopurpleair/_version.py`](./src/ptr727_aiopurpleair/_version.py) carries a placeholder `__version__`, the single source hatchling reads. **Do not hand-edit it to a real version.** The release build, the hub's default PyPI leaf run by `build-release-task.yml`, `sed`s the NBGV-computed PEP 440 version into it on the runner before `uv build`. The published wheel then carries the real version while git stays clean. That version is the release tag's `X.Y.Z`, `SemVer2`'s core. On `develop` the build appends `.dev0`, marking a prerelease. It is not guaranteed to sort above the latest `main` release. Install it by its exact PyPI version, not its release tag. Use `pip install ptr727-aiopurpleair==X.Y.Z.dev0` rather than `pip install --pre ptr727-aiopurpleair`.

### Review and Merge Preconditions

[`GOVERNANCE.md`](./GOVERNANCE.md) "PR Review Etiquette" carries the fleet's review loop and merge gate whole, and this repository now follows it without exception. **A human merge never auto-cuts a release here.** Publishing happens on a code-merge to `main` by an allowlisted bot (`ptr727-codegen[bot]` or `dependabot[bot]`), or on a deliberate dispatch, and the decision has one definition in the hub's `publish-plan-task.yml` that every publisher job gates on.

**Your own merge does not release, and an allowlisted bot's can.** A merge you make to `main` reaches [`publish-release.yml`](./.github/workflows/publish-release.yml)'s push trigger. The `plan` job then returns `publish=false` and emits a `::warning::` naming the actor. So nothing is built or uploaded. The allowlist is exactly `ptr727-codegen[bot]` and `dependabot[bot]`. Any other identity takes that same non-publishing branch, a new App or a renamed one included. A merge to `main` by one of those two publishes a stable release where it touches a path in that workflow's `on.push.paths`. That is how a Dependabot bump reaches PyPI without a human step. Everything else is a deliberate dispatch. Never trigger a `workflow_dispatch` publish without explicit maintainer instruction.

### Release-Train Invariants

When reviewing a pull request that touches [`.github/workflows/`](./.github/workflows/) or the release configuration, check the change against these invariants. Each one is intentional and was reached after a real failure mode, so flag any drift and escalate rather than implementing a relaxation.

- **The publish gate is the same validate suite CI runs.** [`publish-release.yml`](./.github/workflows/publish-release.yml)'s `publish-pypi` job `needs:` the `validate` job. That job reuses the identical hub `validate-task.yml` pin that [`test-pull-request.yml`](./.github/workflows/test-pull-request.yml) runs. It runs lint, the pytest matrix named by `python-versions`, and this repository's `pyright` hook. The steps guarded on `github.event.pull_request` differ, since the publisher's push or dispatch skips them. They are the comments label read, the prose base resolution, the prose gate, and the promotion history check. Reject any change that lets the publish path skip validation, or that forks publish-time validation into a weaker copy. **Since the task is no longer carried here, the pin is what makes them one definition.** So the two `uses:` lines carry the same SHA or the invariant is broken. Reject a change that advances one without the other, Dependabot's bump included. A bump landing on only one is the shape to watch for. The release chain is held the same way. [`test-pull-request.yml`](./.github/workflows/test-pull-request.yml)'s `smoke-build` and [`publish-release.yml`](./.github/workflows/publish-release.yml)'s `publish` both reach the hub's `build-release-task.yml`. The two `uses:` lines carry one SHA, so the two builds share one definition. A workflow-only change, a pin bump included, gets no smoke build on its pull request. A `workflow_dispatch` run of `test-pull-request.yml` on the branch builds it.
- **The package version is the release tag's `X.Y.Z`, and the hub's default PyPI leaf builds and attaches the package.** The leaf computes `X.Y.Z` from `SemVer2`, stamps it, builds, and uploads the wheel + sdist as a release asset. A later step of the `build-pypi` job runs the D1.8 consume check. This repository carries no `build-pypi` hook. Reject a change that adds one back without a recorded reason. `pypi_version_file` must keep naming `src/ptr727_aiopurpleair/_version.py` in both callers, or the build fails, or the consume check rejects the version. Both callers must pass the same `python-versions` as the `validate` job, since the consume check installs and tests under those lines. Reject a change that returns the version source to `AssemblyFileVersion`. `SemVer2` is the release tag, while `AssemblyFileVersion` reaches that tag's `X.Y.Z` only through the height position [`version.json`](./version.json)'s base decides. PyPI versions are immutable, so a version published once stays on PyPI.
- **The `plan` job is the release gate, and every publisher job gates on it.** [`publish-release.yml`](./.github/workflows/publish-release.yml)'s first job calls the hub's `publish-plan-task.yml` at a pinned SHA, and `validate` and `publish` both carry `needs.plan.outputs.publish == 'true'`. Reject a change that removes the gate, that lets a job run without it, or that replaces the pinned reference with a floating one. A human merge must never auto-cut a release.
- **Publishing is a paths-filtered push to `main` plus dispatch, and the paths list is the shipped surface.** The publisher triggers on `push` to `main` only, with `workflow_dispatch` beside it. The filter lists `src/ptr727_aiopurpleair/**`, `pyproject.toml`, `version.json`, and `uv.lock`. It also lists `README.md`, `LICENSE`, `NOTICE`, and `.gitignore`. A file the wheel or the source package ships is an input. So it is listed here and in the pull request filter in `test-pull-request.yml`. `uv.lock` is deliberately in the list: a PyPI version cannot be re-pushed, so a dependency bump must republish to keep the package's declared dependencies current. Reject a change that drops `uv.lock` from the filter, which re-opens the stale-dependency window. Reject one that drops a shipped file from the filter. Reject one that broadens it so unshipped docs, test, or workflow-only changes start publishing. Reject one that re-adds `develop` to the push branches, since a prerelease is a deliberate dispatch here.
- **Publishing is keyless OIDC Trusted Publishing, with no stored token.** The `publish-pypi` job runs in the `pypi` environment with `permissions: id-token: write` and uploads via `pypa/gh-action-pypi-publish` over OIDC. Reject any change that adds a `password:` or `PYPI_API_TOKEN` secret to the publish step. The Trusted Publisher registration plus the `pypi` environment's branch restriction is the whole trust chain.
- **One required check gates merge, named verbatim.** On a `pull_request` run the single aggregator job is exactly `Check pull request workflow status job`. That name is the `context:` the **live** branch rulesets require. That `context:` is applied from the hub's payloads, and this repository carries no copy of them. So nothing a pull request here can edit moves it. **Reject a rename that arrives as a repository-local change only.** An unmatched rename leaves every pull request unmergeable, this one included. CI runs but the required check never resolves. So the change that broke the gate cannot be merged or reverted through the gate. The string is fleet-wide, so moving it starts at the hub and reaches this repository last. [`GOVERNANCE.md`](./GOVERNANCE.md) "Workflow YAML Conventions" enumerates the hub-side surfaces that move together. The only local precondition worth restating is the one a reviewer here can actually check: the live rulesets already require the new string. Confirm that before approving the workflow rename, in POSIX shell (on Windows, WSL2 or Git Bash):

  ```sh
  for id in $(gh api --paginate 'repos/ptr727/aiopurpleair/rulesets?per_page=100' --jq '.[].id'); do
    gh api "repos/ptr727/aiopurpleair/rulesets/$id" \
      --jq '.name + ": " + ([.rules[] | select(.type=="required_status_checks") | .parameters.required_status_checks[].context] | join(", "))'
  done
  ```

- **Dependabot auto-merges every tier, and the required checks are the gate rather than the bump magnitude.** The [merge bot](./.github/workflows/merge-bot-pull-request.yml) enables auto-merge on every Dependabot pull request regardless of semver level, **semver-major included**. A bump that breaks a covered path reds the required checks and stays open, rather than every major being held for human review. The merge step now lives in the hub task this file calls, so there is no local step to filter and a reintroduced tier filter would arrive as a hub change or as a `with:` input here. Reject either: the filter was dropped deliberately so that a green suite, not the bump magnitude, decides the merge.

### Commit Message Examples

[`GOVERNANCE.md`](./GOVERNANCE.md) "Pull Request Title and Commit Message Conventions" carries the rules. These are worked examples in this repository's own subject matter.

```text
Add the GET /v1/organization endpoint
Map InvalidDataReadKeyError to HTTP 400 read-key failures
Return tz-aware UTC datetimes from the timestamp validator
Bump aiohttp from X.Y.Z to X.Y.(Z+1)
Clarify the connection-pooling example in README
```
