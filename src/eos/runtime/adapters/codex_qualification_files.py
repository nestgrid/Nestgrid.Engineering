"""Bounded private collector artifacts; no provider or credential access."""
import hashlib
import os
from pathlib import Path
import stat

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads


LIMIT = 4_194_304


def read(root, relative, limit=LIMIT):
    root = Path(root)
    if (type(relative) is not str or not relative or len(relative) > 4096 or
            Path(relative).is_absolute() or any(p in {'', '.', '..'} for p in relative.split('/'))):
        raise EOSValidationError('Unsafe collector artifact reference', 'denied')
    directory = None
    try:
        if not root.is_absolute() or root != root.resolve(strict=True):
            raise EOSValidationError('Collector root is not canonical', 'denied')
        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        parts = relative.split('/')
        for part in [None, *parts[:-1]]:
            if part is not None:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
                os.close(directory)
                directory = child
            mode = os.fstat(directory)
            if (not stat.S_ISDIR(mode.st_mode) or mode.st_uid != os.getuid() or
                    stat.S_IMODE(mode.st_mode) & 0o077):
                raise EOSValidationError('Collector artifact directory is not private', 'denied')
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, 'rb') as stream:
            mode = os.fstat(stream.fileno())
            if (not stat.S_ISREG(mode.st_mode) or mode.st_uid != os.getuid() or mode.st_nlink != 1 or
                    stat.S_IMODE(mode.st_mode) & 0o077 or mode.st_size > limit):
                raise EOSValidationError('Collector artifact is unsafe or oversized', 'denied')
            value = stream.read(limit + 1)
        if len(value) > limit:
            raise EOSValidationError('Collector artifact exceeds limit', 'denied')
        return value
    except OSError as exc:
        raise EOSValidationError('Collector artifact unavailable', 'unavailable') from exc
    finally:
        if directory is not None:
            os.close(directory)


def record(root, relative, value):
    path = Path(root) / relative
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write((canonical(value) + '\n').encode())
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def json_read(root, relative):
    return loads(read(root, relative).decode('utf-8'))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()
