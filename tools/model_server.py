# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Is the local model server a run's agent talks to still answering, and can it be brought back?

A model server that stops answering part-way through a run fails every task after it in seconds. Those tasks
were never attempted: run_eval.py records them as not measured (error_kind "unavailable"), never as failed.

    KW_MODEL_SERVER_START   the command that starts the model server on this PC, run (detached, through the
                            shell) when it stops answering; unset, the runner only waits for it to come back
    KW_MODEL_SERVER_WAIT_S  how long to wait for it to answer again before the run stops (default 300)
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import Callable, Optional

START_ENV = "KW_MODEL_SERVER_START"
WAIT_ENV = "KW_MODEL_SERVER_WAIT_S"
DEFAULT_WAIT_S = 300
POLL_S = 10


def down(base_url: str, timeout: float = 10.0) -> Optional[str]:
    """Why nothing answers at *base_url* (an OpenAI-compatible root, e.g. http://127.0.0.1:13305/api/v1), or
    None when something does. Any HTTP answer counts, even an error status (a server with a key answers 401, a
    root without /api/v1 answers 404): only a refused or timed-out connection means the server is down. Sends
    KW_LOCAL_API_KEY, as the agents do, when it is set."""
    url = base_url.rstrip("/") + "/models"
    request = urllib.request.Request(url)
    key = os.environ.get("KW_LOCAL_API_KEY")
    if key:
        request.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(request, timeout=timeout):  # noqa: S310 - a local URL the user set
            return None
    except urllib.error.HTTPError:
        return None
    except (urllib.error.URLError, OSError, ValueError) as e:
        return f"GET {url} failed: {getattr(e, 'reason', None) or e}"


def wait_s() -> float:
    """KW_MODEL_SERVER_WAIT_S, checked: a number of seconds, 0 or more."""
    value = os.environ.get(WAIT_ENV, "")
    if not value:
        return float(DEFAULT_WAIT_S)
    try:
        seconds = float(value)
    except ValueError:
        raise ValueError(f"{WAIT_ENV} must be a number of seconds, not {value!r}") from None
    if seconds < 0:
        raise ValueError(f"{WAIT_ENV} must be 0 or more, not {value!r}")
    return seconds


def start(command: str) -> None:
    """Run *command* through the shell, detached from this runner's console and process group. Raises OSError
    when it can't be started. A job object the runner is in (Windows Task Scheduler) may still end it with the
    runner."""
    if sys.platform == "win32":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
        subprocess.Popen(command, shell=True, creationflags=flags, stdin=subprocess.DEVNULL,  # noqa: S602
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    else:
        subprocess.Popen(["/bin/sh", "-c", command], start_new_session=True, stdin=subprocess.DEVNULL,  # noqa: S603
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)


def restore(base_url: str, command: str = "", wait: float = DEFAULT_WAIT_S, *,
            check: Optional[Callable[[str], Optional[str]]] = None, launch: Callable[[str], None] = start,
            sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic,
            say: Callable[[str], None] = lambda line: None) -> Optional[str]:
    """Make sure *base_url* answers: None when it does (at once, or after *command* started it and it came up
    within *wait* seconds; it is checked at least once after the start), else why it still does not. *command*
    empty: only wait. *check* is down()."""
    check = check or (lambda url: down(url))
    why = check(base_url)
    if why is None:
        return None
    say(f"the model server at {base_url} is not answering ({why})")
    if command:
        try:
            launch(command)
        except OSError as e:
            return f"{why}; starting it with {START_ENV} failed: {e}"
        say(f"started it with {START_ENV}; waiting up to {wait:.0f}s for it to answer")
    else:
        say(f"waiting up to {wait:.0f}s for it to answer ({START_ENV} is not set, so nothing restarts it)")
    deadline = clock() + wait
    while True:
        sleep(min(POLL_S, max(0.0, deadline - clock())))
        why = check(base_url)
        if why is None:
            say("it answers again")
            return None
        if clock() >= deadline:
            return f"{why}, still after {wait:.0f}s" + ("" if command else f" ({START_ENV} is not set)")
