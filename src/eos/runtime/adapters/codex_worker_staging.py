"""Seal explicit worker inputs offline. Filesystem materialisation is held."""

from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import stat

from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.runtime.repository import overlaps_protected, relative_parts
from .codex_worker_configuration import worker_configuration


_DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_INPUT_LIMIT = 1_048_576
_AMBIENT_NAMES = {
    "agents.md", "agents.override.md", "auth.json", "config.toml",
    "credentials", "credentials.json", "id_dsa", "id_ecdsa", "id_ed25519", "id_rsa",
}
_KEY_SUFFIXES = {".pem", ".key", ".p12", ".pfx"}


def _relative(value):
    parts = relative_parts(value)
    if (not parts or "/".join(parts) != value or
            any(part.startswith(".") or part.casefold() in _AMBIENT_NAMES or
                Path(part).suffix.casefold() in _KEY_SUFFIXES or
                any(char == ":" or ord(char) < 32 or ord(char) == 127 for char in part)
                for part in parts)):
        raise EOSValidationError("Worker staging path is unsafe or reserved", "denied")
    return Path(*parts)


@contextmanager
def _directory(root_fd, parts, *, cross_device=False):
    fd = os.dup(root_fd)
    try:
        for part in parts:
            # Check the actual spelling even on case-insensitive volumes.
            if part not in os.listdir(fd):
                os.stat(part, dir_fd=fd, follow_symlinks=False)
                raise EOSValidationError("Worker staging directory uses an alias", "denied")
            child = os.open(part, _DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
            if not cross_device and os.fstat(fd).st_dev != os.fstat(root_fd).st_dev:
                raise EOSValidationError("Worker staging path crosses a filesystem", "denied")
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _root(path):
    fd = os.open("/", _DIRECTORY)
    try:
        with _directory(fd, path.parts[1:], cross_device=True) as directory:
            yield directory
    finally:
        os.close(fd)


def _private(fd):
    mode = os.fstat(fd)
    if mode.st_uid != os.getuid() or stat.S_IMODE(mode.st_mode) != 0o700:
        raise EOSValidationError("Worker staging requires owner-private directories", "denied")
    return mode.st_dev, mode.st_ino


def _check_empty_workspace(fd, identity):
    actual = _private(fd)
    if identity is not None and actual != identity:
        raise EOSValidationError("Worker staging workspace changed", "conflicting-authority")
    if os.listdir(fd):
        raise EOSValidationError("Worker staging workspace must be empty", "denied")
    return actual


@contextmanager
def _empty_workspace(workspace, identity=None):
    with _root(workspace) as fd:
        identity = _check_empty_workspace(fd, identity)
        yield identity
        # An open descriptor can still refer to a displaced directory.
        with _root(workspace) as named_fd:
            _check_empty_workspace(named_fd, identity)


def _read(root_fd, path, *, limit=_INPUT_LIMIT):
    return _read_sealed(root_fd, path, limit=limit)[0]


def _read_sealed(root_fd, path, *, limit=_INPUT_LIMIT):
    # Use the repository reader's no-follow approach with the additional
    # single-link check on the actual opened file before reading any bytes.
    with _directory(root_fd, path.parent.parts) as parent:
        if path.name not in os.listdir(parent):
            raise EOSValidationError("Worker input is missing or uses an alias", "denied")
        entry = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        if not stat.S_ISREG(entry.st_mode):
            raise EOSValidationError("Worker input must be an explicit regular file", "denied")
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(path.name, flags, dir_fd=parent), "rb") as stream:
            mode = os.fstat(stream.fileno())
            if (mode != entry or mode.st_nlink != 1 or mode.st_dev != os.fstat(root_fd).st_dev or
                    mode.st_size > limit):
                raise EOSValidationError("Worker input is linked, changed, oversized or unsafe", "denied")
            value = stream.read(limit + 1)
            after = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
            if (len(value) != mode.st_size or os.fstat(stream.fileno()).st_ctime_ns != mode.st_ctime_ns or
                    (after.st_dev, after.st_ino, after.st_ctime_ns) != (mode.st_dev, mode.st_ino, mode.st_ctime_ns)):
                raise EOSValidationError("Worker input changed during staging", "conflicting-authority")
            return value, (mode.st_dev, mode.st_ino, mode.st_ctime_ns)


def _plan(request, source, workspace, controller):
    config = worker_configuration(request, source=source, workspace=workspace, controller=controller)
    source, workspace = Path(source), Path(workspace)
    grant = request["grant"]
    if not grant["read_roots"] or len(grant["write_roots"]) != 1:
        raise EOSValidationError("Worker staging requires explicit files and one output directory", "denied")
    refs = request["input_refs"]
    if refs != grant["authority_refs"] or refs != request["envelope"]["authority_refs"]:
        raise EOSValidationError("Worker staging authority references differ", "conflicting-authority")
    protected = [source / Path(*relative_parts(ref["path"])) for ref in refs]
    paths = {Path(path): "read" for path in grant["read_roots"]}
    paths[Path(grant["write_roots"][0])] = "write"
    mapped = {_relative(path.relative_to(source).as_posix()): mode for path, mode in paths.items()}
    if any(overlaps_protected(path, protected) for path in paths):
        raise EOSValidationError("Worker staging cannot include pinned authority", "denied")
    filesystem = config["permissions"]["eos-worker"]["filesystem"]
    if (any(filesystem.get(path) != "deny" for path in (":root", str(source), str(controller))) or
            filesystem.get(":minimal") != "read" or
            {str(workspace / path): mode for path, mode in mapped.items()} !=
            {path: mode for path, mode in filesystem.items() if mode != "deny" and path != ":minimal"}):
        raise EOSValidationError("Worker staging paths differ from the compiled policy", "conflicting-authority")
    reads = tuple(sorted(path for path, mode in mapped.items() if mode == "read"))
    output, = (path for path, mode in mapped.items() if mode == "write")
    return config, reads, output


def _check_layout(reads, output):
    directories = {}
    for leaf in (*reads, output):
        for path in (leaf, *leaf.parents[:-1]):
            siblings = directories.setdefault(path.parent, set())
            if path.name not in siblings and overlaps_protected(path.name, siblings):
                raise EOSValidationError("Worker staging paths use alias spellings", "denied")
            siblings.add(path.name)


@dataclass(frozen=True, slots=True)
class CodexWorkerInputPlan:
    """Immutable offline inputs and policy binding for a prospective workspace."""

    source: Path
    workspace: Path
    controller: Path
    output_root: Path
    request_sha256: str
    policy_sha256: str
    input_bytes: tuple[tuple[Path, bytes], ...]
    workspace_identity: tuple[int, int]

    @property
    def input_seals(self):
        return tuple((path, hashlib.sha256(data).hexdigest()) for path, data in self.input_bytes)

    def revalidate(self, request) -> None:
        """Recheck the request, policy, selected bytes and empty named workspace."""
        self._revalidate(request, _empty_workspace(self.workspace, self.workspace_identity))

    def _revalidate(self, request, workspace_check) -> None:
        try:
            if digest(request) != self.request_sha256:
                raise EOSValidationError("Worker staging request changed", "conflicting-authority")
            config, reads, output = _plan(request, self.source, self.workspace, self.controller)
            if digest(config) != self.policy_sha256:
                raise EOSValidationError("Worker staging policy changed", "conflicting-authority")
            if (tuple(path for path, _ in self.input_bytes) != reads or
                    self.output_root != self.workspace / output):
                raise EOSValidationError("Worker staging layout changed", "conflicting-authority")
            with workspace_check, _root(self.source) as source_fd:
                for path, data in self.input_bytes:
                    if _read(source_fd, path) != data:
                        raise EOSValidationError("Worker staging input seal changed", "conflicting-authority")
        except EOSValidationError:
            raise
        except (OSError, ValueError, RuntimeError) as exc:
            raise EOSValidationError("Worker staging cannot be revalidated safely", "denied") from exc


def prepare_worker_inputs(request, *, source, workspace, controller) -> CodexWorkerInputPlan:
    """Seal selected file bytes for an empty workspace without writing to it.

    Materialisation and launch require a separately verified protected
    namespace stable from preparation through trusted launch consumption.
    Read-only name and identity checks do not establish that protection.
    """
    try:
        config, reads, output = _plan(request, source, workspace, controller)
        request_sha, policy_sha = digest(request), digest(config)
        source, workspace, controller = map(Path, (source, workspace, controller))
        _relative(workspace.as_posix().lstrip("/"))
        if Path.home().resolve().is_relative_to(workspace):
            raise EOSValidationError("Worker staging cannot use an ambient home directory", "denied")
        _check_layout(reads, output)
        with _empty_workspace(workspace) as identity, _root(source) as source_fd:
            # The original output can be absent or a directory; never copy its contents.
            try:
                with _directory(source_fd, output.parts):
                    pass
            except FileNotFoundError:
                pass
            inputs = tuple((path, _read(source_fd, path)) for path in reads)
        return CodexWorkerInputPlan(source, workspace, controller, workspace / output, request_sha, policy_sha,
                                   inputs, identity)
    except EOSValidationError:
        raise
    except (OSError, ValueError, RuntimeError) as exc:
        raise EOSValidationError("Worker inputs cannot be prepared safely", "denied") from exc
