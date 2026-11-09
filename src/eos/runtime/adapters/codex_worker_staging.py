"""Prepare and recheck the offline workspace for one file-scoped assignment."""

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


def _read(root_fd, path, *, staged=False):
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
                    mode.st_size > _INPUT_LIMIT or
                    (staged and (mode.st_uid != os.getuid() or stat.S_IMODE(mode.st_mode) != 0o600))):
                raise EOSValidationError("Worker input is linked, changed, oversized or unsafe", "denied")
            value = stream.read(_INPUT_LIMIT + 1)
            after = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
            if (len(value) != mode.st_size or os.fstat(stream.fileno()).st_ctime_ns != mode.st_ctime_ns or
                    (after.st_dev, after.st_ino, after.st_ctime_ns) != (mode.st_dev, mode.st_ino, mode.st_ctime_ns)):
                raise EOSValidationError("Worker input changed during staging", "conflicting-authority")
            return value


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


def _inventory(reads, output):
    directories = {Path(): set(), output: set()}
    for leaf in (*reads, output):
        for path in (leaf, *leaf.parents[:-1]):
            siblings = directories.setdefault(path.parent, set())
            if path.name not in siblings and overlaps_protected(path.name, siblings):
                raise EOSValidationError("Worker staging paths use alias spellings", "denied")
            siblings.add(path.name)
    return directories


def _sha(value):
    return hashlib.sha256(value).hexdigest()


@dataclass(frozen=True)
class CodexWorkerStaging:
    """Trusted in-memory seals for revalidation immediately before future launch."""

    source: Path
    workspace: Path
    controller: Path
    output_root: Path
    request_sha256: str
    policy_sha256: str
    input_seals: tuple[tuple[Path, str], ...]
    workspace_identity: tuple[int, int]

    def revalidate(self, request):
        """Return the checked policy after verifying the source and exact staged tree."""
        try:
            if digest(request) != self.request_sha256:
                raise EOSValidationError("Worker staging request changed", "conflicting-authority")
            config, reads, output = _plan(request, self.source, self.workspace, self.controller)
            if digest(config) != self.policy_sha256:
                raise EOSValidationError("Worker staging policy changed", "conflicting-authority")
            with _root(self.workspace) as workspace_fd, _root(self.source) as source_fd:
                if _private(workspace_fd) != self.workspace_identity:
                    raise EOSValidationError("Worker staging workspace changed", "conflicting-authority")
                for path, children in _inventory(reads, output).items():
                    with _directory(workspace_fd, path.parts) as directory:
                        _private(directory)
                        if set(os.listdir(directory)) != children:
                            raise EOSValidationError("Worker staging inventory changed", "conflicting-authority")
                for path, sha in self.input_seals:
                    if (_sha(_read(source_fd, path)) != sha or
                            _sha(_read(workspace_fd, path, staged=True)) != sha):
                        raise EOSValidationError("Worker staging input seal changed", "conflicting-authority")
            return config
        except EOSValidationError:
            raise
        except (OSError, ValueError, RuntimeError) as exc:
            raise EOSValidationError("Worker staging cannot be revalidated safely", "denied") from exc


def stage_worker_inputs(request, *, source, workspace, controller):
    """Copy only selected files into a precreated empty workspace; launch nothing.

    The caller owns workspace disposal. A failed write may leave a partial tree,
    which cannot be restaged or used as a successful staging result.
    """
    try:
        config, reads, output = _plan(request, source, workspace, controller)
        request_sha, policy_sha = digest(request), digest(config)
        source, workspace, controller = map(Path, (source, workspace, controller))
        _relative(workspace.as_posix().lstrip("/"))
        if Path.home().resolve().is_relative_to(workspace):
            raise EOSValidationError("Worker staging cannot use an ambient home directory", "denied")
        directories = _inventory(reads, output)
        with _root(workspace) as workspace_fd, _root(source) as source_fd:
            identity = _private(workspace_fd)
            if os.listdir(workspace_fd):
                raise EOSValidationError("Worker staging workspace must be empty", "denied")
            # The original output can be absent or a directory; never copy its contents.
            try:
                with _directory(source_fd, output.parts):
                    pass
            except FileNotFoundError:
                pass
            inputs = {path: _read(source_fd, path) for path in reads}
            for path in sorted(directories, key=lambda path: (len(path.parts), path)):
                if path.parts:
                    with _directory(workspace_fd, path.parent.parts) as parent:
                        os.mkdir(path.name, 0o700, dir_fd=parent)
            for path, data in inputs.items():
                with _directory(workspace_fd, path.parent.parts) as parent:
                    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
                    with os.fdopen(os.open(path.name, flags, 0o600, dir_fd=parent), "wb") as stream:
                        stream.write(data)
        staged = CodexWorkerStaging(source, workspace, controller, workspace / output, request_sha, policy_sha,
                                    tuple((path, _sha(data)) for path, data in inputs.items()), identity)
        staged.revalidate(request)
        return staged
    except EOSValidationError:
        raise
    except (OSError, ValueError, RuntimeError) as exc:
        raise EOSValidationError("Worker inputs cannot be staged safely", "denied") from exc
