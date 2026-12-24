"""Load the live-test credentials.

``load_env()`` is shared by ``test_live_api``, which reads the result, and
``test_live_env``, which tests the loader without the live API.
"""

from __future__ import annotations

import io
import os
from pathlib import Path

from dotenv import dotenv_values

_HOST_ENV_PARTS = (".secrets", "aiopurpleair_live_test.env")


def load_env() -> dict[str, str]:
    """Merge the environment with a dotenv credentials file, refusing an unreadable one.

    The file is the path in ``AIOPURPLEAIR_TEST_ENV`` when set, which must exist.
    Otherwise it is the first that exists of the repository-root ``.env.test`` and
    ``~/.secrets/aiopurpleair_live_test.env``, and neither existing loads no file.
    """
    values = dict(os.environ)
    named = os.environ.get("AIOPURPLEAIR_TEST_ENV")
    candidates = (
        [Path(named)]
        if named
        else [Path(__file__).resolve().parent.parent / ".env.test", Path.home().joinpath(*_HOST_ENV_PARTS)]
    )
    for path in candidates:
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            if named:
                raise RuntimeError(
                    f"AIOPURPLEAIR_TEST_ENV names {path}, which does not exist: fix or unset it, then re-run"
                ) from None
            continue
        except (OSError, UnicodeDecodeError) as err:
            reason = err.strerror if isinstance(err, OSError) else f"not valid UTF-8 ({err.reason})"
            raise RuntimeError(f"cannot read credentials file {path}: {reason}: fix it, then re-run") from err
        break
    else:
        return values
    for key, value in dotenv_values(stream=io.StringIO(text), interpolate=False).items():
        if value is not None:
            values.setdefault(key, value)
    return values
