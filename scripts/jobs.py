"""Programs that a task runs side by side, and ends together."""

import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from contextlib import suppress
from pathlib import Path
from types import FrameType
from typing import IO, Final, NoReturn

Job = subprocess.Popen[bytes]

# The jobs don't get these from the terminal, so the task has to end them.
ENDINGS: Final = (signal.SIGHUP, signal.SIGINT, signal.SIGTERM)


def _interrupt(_signal: int, _frame: FrameType | None) -> NoReturn:
    # A second Ctrl-C would cut the cleanup short.
    for signal_number in ENDINGS:
        signal.signal(signal_number, signal.SIG_IGN)
    raise KeyboardInterrupt


def interrupt_once() -> None:
    """Raise KeyboardInterrupt on the first Ctrl-C, SIGTERM or hangup, ignore the next."""
    # It ignores the hangup, so that a task outlives its terminal.
    nohup = signal.getsignal(signal.SIGHUP) is signal.SIG_IGN
    for signal_number in ENDINGS:
        if not (nohup and signal_number == signal.SIGHUP):
            signal.signal(signal_number, _interrupt)


def exit_status(returncode: int) -> int:
    """Turn the return code of a program into the status that a shell would report."""
    return 128 - returncode if returncode < 0 else returncode


def run_task(main: Callable[[], int | None]) -> NoReturn:
    """Run a task, and end with its status, that of a program that failed, or 130."""
    interrupt_once()
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as error:
        sys.exit(exit_status(error.returncode))
    except KeyboardInterrupt:
        sys.exit(130)


def start(
    command: Sequence[str | Path],
    output: IO[bytes] | None = None,
    env: Mapping[str, str] | None = None,
) -> Job:
    """Start a program in a process group of its own, so that `stop` finds all it starts.

    Args:
        command: The program and its arguments.
        output: Where its output and errors go, if not where those of this task go.
        env: Its environment, if that isn't the one of this task.
    """
    return subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=output,
        stderr=subprocess.STDOUT if output else None,
        env=env,
        process_group=0,
    )


def first_to_end(jobs: Iterable[Job], deadline: float = float("inf")) -> Job | None:
    """Wait for any of the jobs, or return None at the deadline on the monotonic clock."""
    waiting = list(jobs)
    while True:
        for job in waiting:
            if job.poll() is not None:
                return job
        if time.monotonic() >= deadline:
            return None
        time.sleep(0.05)


def stop(jobs: Iterable[Job], signal_number: signal.Signals) -> None:
    """Send a signal to jobs and to all that they started."""
    for job in jobs:
        # It may have ended. macOS says "not permitted" until somebody has waited for it.
        with suppress(ProcessLookupError, PermissionError):
            os.killpg(job.pid, signal_number)
