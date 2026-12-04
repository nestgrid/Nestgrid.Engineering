"""Bounded local process supervision, independent of providers and lifecycle authority."""
import os
import hashlib
from pathlib import Path
import selectors
import signal
import stat
import subprocess
import time

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical


class ProcessSupervisor:
    """Run only a trusted, already bound invocation; this supplies no isolation."""

    def __init__(self):
        self._active = {}
        self._cancelled = set()

    def cancel(self, attempt_id):
        self._cancelled.add(attempt_id)
        # The run loop owns all signalling/reaping, avoiding competing waiters.
        return {"status": "unknown", "outcome": "unknown", "process_exited": False}

    def is_cancelled(self, attempt_id):
        return attempt_id in self._cancelled

    def run(self, attempt_id, argv, *, cwd, environment, diagnostics, deadline_seconds,
            cancel_grace_seconds, revalidate, stop_requested=None,
            stdout_limit=16_777_216, stderr_limit=1_048_576, umask=None):
        if attempt_id in self._active or attempt_id in self._cancelled:
            raise EOSValidationError("Attempt is active or cancelled", "denied")
        if (not isinstance(argv, (tuple, list)) or not argv or
                any(not isinstance(v, str) or not v or "\x00" in v for v in argv) or
                type(deadline_seconds) is not int or not 0 < deadline_seconds <= 600 or
                type(cancel_grace_seconds) is not int or not 0 < cancel_grace_seconds <= 30 or
                type(stdout_limit) is not int or not 0 < stdout_limit <= 16_777_216 or
                type(stderr_limit) is not int or not 0 < stderr_limit <= 1_048_576 or
                (umask is not None and (type(umask) is not int or umask != 0o077)) or
                not isinstance(environment, dict) or
                any(not isinstance(k, str) or not isinstance(v, str) or "\x00" in k + v or "=" in k for k,v in environment.items())):
            raise EOSValidationError("Invalid trusted process specification", "denied")
        cwd, diagnostics = Path(cwd), Path(diagnostics)
        for directory in (cwd, diagnostics.parent):
            if directory != directory.resolve(strict=True) or not directory.is_dir():
                raise EOSValidationError("Unsafe process directory", "denied")
        mode = diagnostics.parent.stat()
        if mode.st_uid != os.getuid() or stat.S_IMODE(mode.st_mode) & 0o077:
            raise EOSValidationError("Process evidence parent must be private", "denied")
        diagnostics.mkdir(mode=0o700)  # Exclusive: an attempted invocation cannot replay.
        self._record(diagnostics / "invocation.json", {"argv": list(argv), "cwd": str(cwd),
            "environment_keys": sorted(environment), "stdin": "DEVNULL", "close_fds": True,
            "start_new_session": True, "deadline_seconds": deadline_seconds,
            "cancel_grace_seconds": cancel_grace_seconds, "stdout_limit": stdout_limit, "stderr_limit": stderr_limit,
            **({'umask': umask} if umask is not None else {})})
        streams = {}
        process = None
        reason = None
        started = False
        outcome = {"started": False, "returncode": None, "reason": "pre-launch-aborted"}
        counts = {"stdout": 0, "stderr": 0}
        selector = selectors.DefaultSelector()
        try:
            for name in ("stdout", "stderr"):
                fd = os.open(diagnostics / (name + ".bin"), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                streams[name] = os.fdopen(fd, "wb")
            revalidate()  # Recheck current files/authority immediately before Popen.
            if attempt_id in self._cancelled or (stop_requested and stop_requested()):
                raise EOSValidationError("Invocation stopped before launch", "cancelled")
            process = subprocess.Popen(list(argv), cwd=cwd, env=dict(environment), stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False, close_fds=True, start_new_session=True,
                **({'umask': umask} if umask is not None else {}))
            started = True
            self._active[attempt_id] = process
            self._record(diagnostics / "process.json", {"pid": process.pid, "process_group": process.pid,
                "scope": "Diagnostic only; never an authorisation to signal a PID after restart."})
            for name, pipe in (("stdout", process.stdout), ("stderr", process.stderr)):
                os.set_blocking(pipe.fileno(), False)
                selector.register(pipe, selectors.EVENT_READ, name)
            deadline = time.monotonic() + deadline_seconds
            terminating = None
            killed = False
            while selector.get_map() or process.poll() is None:
                now = time.monotonic()
                if reason is None:
                    if attempt_id in self._cancelled or (stop_requested and stop_requested()):
                        reason = "cancelled"
                    elif now >= deadline:
                        reason = "deadline"
                if reason and terminating is None:
                    self._signal(process, signal.SIGTERM)
                    terminating = now
                if terminating is not None and now - terminating >= cancel_grace_seconds and not killed:
                    self._signal(process, signal.SIGKILL)
                    killed = True
                # Descendants retaining pipes must not hold the controller forever.
                if terminating is not None and now - terminating >= cancel_grace_seconds + 2:
                    break
                for key, _ in selector.select(timeout=0.05):
                    try:
                        data = os.read(key.fileobj.fileno(), 65536)
                    except BlockingIOError:
                        continue
                    if not data:
                        selector.unregister(key.fileobj)
                        continue
                    name = key.data
                    limit = stdout_limit if name == "stdout" else stderr_limit
                    room = max(0, limit - counts[name])
                    streams[name].write(data[:room])
                    counts[name] += min(len(data), room)
                    if len(data) > room:
                        reason = reason or "output-limit"
            if process.poll() is None:
                self._signal(process, signal.SIGKILL)
            process.wait(timeout=2)
            outcome = {"started": True, "returncode": process.returncode, "reason": reason,
                    "stdout_path": diagnostics / "stdout.bin", "stderr_path": diagnostics / "stderr.bin",
                    "retained_bytes": counts}
            return outcome
        except (OSError, subprocess.SubprocessError):
            # OS exception text may expose invocation/configuration data.
            outcome = {"started": started, "returncode": None, "reason": "supervisor-unavailable",
                    "stdout_path": diagnostics / "stdout.bin", "stderr_path": diagnostics / "stderr.bin",
                    "retained_bytes": counts}
            return outcome
        finally:
            selector.close()
            try:
                if process is not None and process.poll() is None:
                    try:
                        self._signal(process, signal.SIGKILL)
                        process.wait(timeout=2)
                    except (OSError, subprocess.SubprocessError):
                        pass  # Uncertainty survives; never assert that effects stopped.
            finally:
                if process is not None:
                    for pipe in (process.stdout, process.stderr):
                        if pipe is not None:
                            pipe.close()
                if process is None or process.poll() is not None:
                    self._active.pop(attempt_id, None)
                for stream in streams.values():
                    stream.close()
                # Raw termination and byte receipts precede any adapter judgement.
                # This is not proof that background/external effects have stopped.
                self._record(diagnostics / "outcome.json", {
                    "started": started, "returncode": outcome["returncode"],
                    "reason": "supervision-aborted" if started and outcome["reason"] == "pre-launch-aborted" else outcome["reason"], "retained_bytes": counts,
                    "streams": {name: hashlib.sha256((diagnostics / (name + ".bin")).read_bytes()).hexdigest()
                                for name in streams}})

    @staticmethod
    def _record(path, value):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w") as stream:
            stream.write(canonical(value) + "\n")

    @staticmethod
    def _signal(process, sig):
        # Only Popen objects registered by this supervisor reach this method.
        if process.pid <= 1 or process.pid == os.getpgrp():
            raise EOSValidationError("Unsafe process group", "denied")
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            pass
