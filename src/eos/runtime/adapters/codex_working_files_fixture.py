"""Disposable files for a fixed, trusted local helper.

The controller owns the temporary namespace and is its sole same-UID writer
until launch. Only the embedded helper runs there, and it spawns no children.
Private modes and descriptor checks do not contain hostile same-UID code.
"""
from base64 import b64encode
from contextlib import contextmanager, nullcontext
import hashlib
import os
from pathlib import Path
import secrets
import shutil
import stat
import sys

from eos.core.contracts import validate_record
from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads
from eos.runtime.process_supervisor import ProcessSupervisor
from eos.runtime.repository import overlaps_protected
from .codex_worker_staging import (
    _INPUT_LIMIT, _check_layout, _directory, _private, _read, _read_sealed, _relative, _root,
    prepare_worker_inputs,
)


_OUTPUT_LIMIT = 65_536
_STDOUT_LIMIT = 131_072
_FILE_COUNT = 4

# Only sealed data crosses into this program. Neither command text, executable
# paths nor environment entries come from a Request or a fixture output.
_HELPER = """
from base64 import b64decode
from contextlib import contextmanager
from hashlib import sha256
import json
import os
import stat
import sys

cwd, control, seal, device, inode = sys.argv[1:]
flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
root = os.open(".", flags)

def identity(fd):
    info = os.fstat(fd)
    return [info.st_dev, info.st_ino]

def check_cwd():
    if os.getcwd() != cwd or identity(root) != [int(device), int(inode)]:
        raise ValueError("fixture cwd changed")

check_cwd()
fd = os.open(control, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
with os.fdopen(fd, "rb") as stream:
    info = os.fstat(stream.fileno())
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("unsafe fixture specification")
    raw = stream.read(1048577)
if len(raw) > 1048576 or sha256(raw).hexdigest() != seal:
    raise ValueError("fixture specification changed")
spec = json.loads(raw)

@contextmanager
def parent(path):
    parts = path.split("/")
    fd = os.dup(root)
    try:
        for index, part in enumerate(parts[:-1], 1):
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
            if identity(fd) != spec["directories"]["/".join(parts[:index])]:
                raise ValueError("fixture directory changed")
        yield fd, parts[-1]
    finally:
        os.close(fd)

for name, seal in spec["inputs"]:
    with parent(name) as (fd, leaf):
        source = os.open(leaf, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        with os.fdopen(source, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError("unsafe fixture input")
            data = stream.read(1048577)
    if len(data) > 1048576 or sha256(data).hexdigest() != seal:
        raise ValueError("fixture input changed")
for name, data in spec["outputs"].items():
    check_cwd()
    with parent(name) as (fd, leaf):
        output = os.open(leaf, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
        with os.fdopen(output, "wb") as stream:
            stream.write(b64decode(data, validate=True))
sys.stdout.buffer.write(b64decode(spec["stdout"], validate=True))
"""


def _write(fd, name, data):
    leaf = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
    with os.fdopen(leaf, "wb") as stream:
        stream.write(data)


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _temporary_base():
    base = {"darwin": Path("/private/tmp"), "linux": Path("/tmp")}.get(sys.platform)
    if (base is None or os.getuid() != os.geteuid() or not shutil.rmtree.avoids_symlink_attacks or
            not {os.open, os.stat, os.mkdir} <= os.supports_dir_fd or os.listdir not in os.supports_fd):
        raise EOSValidationError("Safe disposable fixture operations are unavailable", "unsupported-capability")
    for parent in base.parents:
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise EOSValidationError("Fixture temporary ancestry is unsafe", "denied")
    return base


class _WorkingFilesLease:
    def __init__(self, request, namespace, namespace_fd, workspace_fd, control_fd):
        self._request = request
        self._namespace = namespace
        self._namespace_identity = _private(namespace_fd)
        self._work_fd = workspace_fd
        self._control_fd = control_fd
        self._control_identity = _private(control_fd)
        self._directories = {Path("."): _private(workspace_fd)}
        self.workspace = namespace / "work"
        self._control = namespace / "control"
        self._attempted = False
        self._closed = False
        self._candidates = None
        self._input_stamps = None
        self._output_stamps = None
        self._stdout = None

    def _check_namespace(self):
        with _root(self._namespace) as named:
            if _private(named) != self._namespace_identity or set(os.listdir(named)) != {"work", "control"}:
                raise EOSValidationError("Fixture namespace was displaced", "conflicting-authority")
            with _directory(named, ("control",)) as control, _directory(named, ("work",)) as work:
                if _private(control) != self._control_identity:
                    raise EOSValidationError("Fixture control directory was displaced", "conflicting-authority")
                for path, identity in self._directories.items():
                    with _directory(work, path.parts) as fd:
                        if _private(fd) != identity:
                            raise EOSValidationError("Fixture workspace directory was displaced",
                                                     "conflicting-authority")

    def _prepare(self, source, controller):
        self.plan = prepare_worker_inputs(self._request, source=source, workspace=self.workspace,
                                          controller=controller)
        self.plan.revalidate(self._request)
        self.output_root = self.plan.output_root
        self._output_relative = self.output_root.relative_to(self.workspace)
        directories = {self._output_relative, *self._output_relative.parents}
        for path, _ in self.plan.input_bytes:
            directories.update(path.parents)
        directories.discard(Path("."))
        for path in sorted(directories, key=lambda item: (len(item.parts), item)):
            self._check_namespace()
            with _directory(self._work_fd, path.parent.parts) as fd:
                if _private(fd) != self._directories[path.parent]:
                    raise EOSValidationError("Fixture staging parent changed", "conflicting-authority")
                os.mkdir(path.name, mode=0o700, dir_fd=fd)
            with _directory(self._work_fd, path.parts) as fd:
                self._directories[path] = _private(fd)
        for path, data in self.plan.input_bytes:
            self._check_namespace()
            with _directory(self._work_fd, path.parent.parts) as fd:
                if _private(fd) != self._directories[path.parent]:
                    raise EOSValidationError("Fixture staging parent changed", "conflicting-authority")
                _write(fd, path.name, data)
        self.revalidate()

    def _inspect(self, outputs, request=None):
        if self._closed:
            raise EOSValidationError("Fixture workspace lease has closed", "denied")
        try:
            self._check_namespace()
            self.plan._revalidate(self._request if request is None else request, nullcontext())
            entries = {path: set() for path in self._directories}
            for path in (*self._directories, *(path for path, _ in self.plan.input_bytes), *outputs):
                if path.parts:
                    entries[path.parent].add(path.name)
            for path, names in entries.items():
                with _directory(self._work_fd, path.parts) as fd:
                    if set(os.listdir(fd)) != names:
                        raise EOSValidationError("Fixture workspace inventory differs", "denied")
            input_stamps = {}
            for path, data in self.plan.input_bytes:
                raw, stamp = _read_sealed(self._work_fd, path)
                if raw != data:
                    raise EOSValidationError("Fixture staged input changed", "conflicting-authority")
                input_stamps[path] = stamp
            if self._input_stamps is not None and input_stamps != self._input_stamps:
                raise EOSValidationError("Fixture staged input was replaced", "conflicting-authority")
            candidates, output_stamps = {}, {}
            for path, data in outputs.items():
                raw, stamp = _read_sealed(self._work_fd, path, limit=_OUTPUT_LIMIT)
                if raw != data:
                    raise EOSValidationError("Fixture output bytes changed", "conflicting-authority")
                candidates[path], output_stamps[path] = raw, stamp
            if self._output_stamps is not None and output_stamps != self._output_stamps:
                raise EOSValidationError("Fixture output was replaced", "conflicting-authority")
            if (self._stdout is not None and
                    _read_sealed(self._control_fd, Path("diagnostics/stdout.bin"),
                                 limit=_STDOUT_LIMIT) != self._stdout):
                raise EOSValidationError("Fixture stdout changed", "conflicting-authority")
            self._check_namespace()
            self._input_stamps = input_stamps
            return candidates, output_stamps
        except OSError as exc:
            raise EOSValidationError("Fixture namespace or evidence is unavailable", "conflicting-authority") from exc

    def revalidate(self, request=None):
        self._inspect(self._candidates or {}, request)

    def launch(self, outputs, *, stdout=b"", revalidate=None, after_run=None, stop_requested=None):
        """Run once, calling trusted checks before launch and before accepting evidence."""
        if self._attempted:
            raise EOSValidationError("Fixture workspace launch has already been attempted", "denied")
        if (type(outputs) is not dict or not 0 < len(outputs) <= _FILE_COUNT or
                any(type(name) is not str or type(raw) is not bytes or len(raw) > _OUTPUT_LIMIT
                    for name, raw in outputs.items()) or type(stdout) is not bytes or len(stdout) > _STDOUT_LIMIT):
            raise EOSValidationError("Fixture output specification exceeds its bounds", "denied")
        files = {_relative(name): raw for name, raw in outputs.items()}
        if any(path.parent != self._output_relative for path in files):
            raise EOSValidationError("Fixture output must be a file in its assigned directory", "denied")
        _check_layout(tuple(files), self._output_relative)
        spec = canonical({
            "directories": {path.as_posix(): identity for path, identity in self._directories.items()},
            "inputs": [(path.as_posix(), seal) for path, seal in self.plan.input_seals],
            "outputs": {path.as_posix(): b64encode(raw).decode("ascii") for path, raw in files.items()},
            "stdout": b64encode(stdout).decode("ascii"),
        }).encode("utf-8")
        if len(spec) > _INPUT_LIMIT:
            raise EOSValidationError("Fixture launch specification exceeds its limit", "denied")
        self.revalidate()
        self._attempted = True
        _write(self._control_fd, "launch.json", spec)
        executable = Path(sys.executable).resolve(strict=True)
        executable_info = executable.stat()
        if not stat.S_ISREG(executable_info.st_mode) or not executable_info.st_mode & 0o111:
            raise EOSValidationError("Fixed fixture interpreter is unavailable", "unsupported-capability")

        def admit():
            if revalidate is not None:
                revalidate()
            self.revalidate()
            if (executable != executable.resolve(strict=True) or _stamp(executable.stat()) != _stamp(executable_info) or
                    _read(self._control_fd, Path("launch.json")) != spec):
                raise EOSValidationError("Fixed fixture invocation changed", "conflicting-authority")

        grant = self._request["grant"]
        dev, ino = self._directories[Path(".")]
        argv = [str(executable), "-I", "-S", "-B", "-c", _HELPER, str(self.workspace),
                str(self._control / "launch.json"), hashlib.sha256(spec).hexdigest(), str(dev), str(ino)]
        outcome = ProcessSupervisor().run(self._request["attempt_id"], argv, cwd=self.workspace,
            environment={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
                         "HOME": str(self._control), "TMPDIR": str(self._control)},
            diagnostics=self._control / "diagnostics", deadline_seconds=min(grant["deadline_seconds"], 30),
            cancel_grace_seconds=min(grant["cancel_grace_seconds"], 1),
            revalidate=admit, stop_requested=stop_requested, stdout_limit=_STDOUT_LIMIT, stderr_limit=_OUTPUT_LIMIT,
            umask=0o077)
        if outcome["started"] and after_run is not None:
            after_run()
        if outcome["started"] and outcome["returncode"] == 0 and outcome["reason"] is None:
            # The fixed helper has exited and cannot leave a background writer.
            captured = _read_sealed(self._control_fd, Path("diagnostics/stdout.bin"), limit=_STDOUT_LIMIT)
            if captured[0] != stdout:
                raise EOSValidationError("Fixture stdout differs from the sealed data", "conflicting-authority")
            self._candidates, self._output_stamps = self._inspect(files)
            self._stdout = captured
        return outcome

    def collect(self, logical_path):
        path = _relative(logical_path)
        if self._candidates is None or path not in self._candidates:
            raise EOSValidationError("No stopped fixture output is eligible for collection", "denied")
        candidates, _ = self._inspect(self._candidates)
        return candidates[path]

    def transcript(self):
        if self._stdout is None:
            raise EOSValidationError("No stopped fixture transcript is eligible", "denied")
        self.revalidate()
        return self._stdout[0]


@contextmanager
def prepare_working_files(request, *, source, controller):
    """Allocate a single-use fixture lease outside repository and controller."""
    request = loads(canonical(validate_record("Request", request)))
    base = _temporary_base()
    name = "eos-working-" + secrets.token_hex(16)
    namespace = base / name
    if overlaps_protected(namespace, (Path(source).resolve(), Path(controller).resolve(),
                                      *request["grant"]["protected_paths"])):
        raise EOSValidationError("Fixture namespace overlaps a protected location", "denied")
    with _root(base) as base_fd:
        info = os.fstat(base_fd)
        if info.st_uid != 0 or not info.st_mode & stat.S_ISVTX:
            raise EOSValidationError("Fixture temporary directory lacks trusted sticky ownership", "denied")
        os.mkdir(name, mode=0o700, dir_fd=base_fd)
        lease, identity = None, None
        try:
            with _directory(base_fd, (name,)) as root_fd:
                identity = _private(root_fd)
                for part in ("work", "control"):
                    os.mkdir(part, mode=0o700, dir_fd=root_fd)
                with _directory(root_fd, ("work",)) as work, _directory(root_fd, ("control",)) as control:
                    lease = _WorkingFilesLease(request, namespace, root_fd, work, control)
                    lease._prepare(source, controller)
                    yield lease
        finally:
            handling_error = sys.exc_info()[0] is not None
            if lease is not None:
                lease._closed = True
            try:
                with _directory(base_fd, (name,)) as named:
                    if _private(named) != identity:
                        raise EOSValidationError("Refusing cleanup of a displaced fixture namespace", "denied")
                if lease is not None:
                    lease._check_namespace()
                shutil.rmtree(name, dir_fd=base_fd)
            except (EOSValidationError, OSError) as exc:
                if not handling_error:
                    raise EOSValidationError("Fixture namespace cannot be safely cleaned", "denied") from exc
