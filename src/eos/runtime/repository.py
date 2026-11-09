"""Read explicit EOS inputs without following path escapes or credential directories."""
import hashlib
import os
import unicodedata
from pathlib import Path, PurePosixPath
from eos.core.errors import EOSValidationError
from eos.core.metadata import require_section

_FORBIDDEN = {".git", ".codex", ".aws", ".ssh", ".claude"}


def relative_parts(name: str):
    path = PurePosixPath(name)
    if (not name or path.is_absolute() or ".." in path.parts or "\\" in name or
            any(part.casefold() in _FORBIDDEN for part in path.parts)):
        raise EOSValidationError("Input path is outside permitted EOS content", "denied")
    return path.parts


def overlaps_protected(path, protected):
    # Reject ambiguous spellings even on a case-sensitive filesystem so the
    # same grant cannot gain access when used on a case-insensitive volume.
    def folded_parts(value):
        return tuple(unicodedata.normalize("NFD", part.casefold()) for part in Path(value).parts)

    parts = folded_parts(path)
    for locked in protected:
        other = folded_parts(locked)
        shared = min(len(parts), len(other))
        if parts[:shared] == other[:shared]:
            return True
    return False


def read_bytes(root: Path, name: str, limit=1_048_576) -> bytes:
    parts = relative_parts(name)
    if not parts:
        raise EOSValidationError("Expected a file path")
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        leaf = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        try:
            import stat
            if not stat.S_ISREG(os.fstat(leaf).st_mode):
                raise EOSValidationError("Authority input is not a regular file", "denied")
            with os.fdopen(leaf, "rb", closefd=False) as stream:
                value = stream.read(limit + 1)
            if len(value) > limit:
                raise EOSValidationError("Authority input exceeds size limit")
            return value
        finally:
            os.close(leaf)
    except OSError as exc:
        raise EOSValidationError("Input unavailable or unsafe path", "denied") from exc
    finally:
        os.close(fd)


def read_source(root: Path, source: dict):
    raw = read_bytes(root, source["path"])
    try:
        text = raw.decode("utf-8")
    except UnicodeError as exc:
        raise EOSValidationError("Authority input must be UTF-8") from exc
    require_section(text, source["section"])
    sha = hashlib.sha256(raw).hexdigest()
    if source.get("sha256") and source["sha256"] != sha:
        raise EOSValidationError("Pinned authority changed", "conflicting-authority")
    ref = {"schema_version": 1, "kind": source["kind"], "path": source["path"],
           "section": source["section"], "sha256": sha, "revision": f"snapshot:{sha}"}
    return ref, text


def validate_refs(root: Path, refs: list):
    for ref in refs:
        read_source(root, ref)
