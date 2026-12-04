"""Metadata-only home checks for the pinned macOS native provider."""
import os
from pathlib import Path
import re
import stat

from eos.core.errors import EOSValidationError


class CodexProviderHome:
    @classmethod
    def validate(cls, home, executable):
        # Never follow directory links or open a credential file during inspection.
        pending = [home]
        links = []
        try:
            while pending:
                directory = pending.pop()
                with os.scandir(directory) as entries:
                    for entry in entries:
                        if entry.name == 'auth.json':
                            raise EOSValidationError("Provider home contains forbidden file credentials", "denied")
                        metadata = entry.stat(follow_symlinks=False)
                        path = Path(entry.path)
                        if stat.S_ISLNK(metadata.st_mode):
                            links.append(path)
                        elif stat.S_ISDIR(metadata.st_mode):
                            pending.append(path)
            checked = set()
            for link in links:
                relative = link.relative_to(home)
                if (len(relative.parts) != 4 or relative.parts[:2] != ('tmp', 'arg0-macos') or
                        not re.fullmatch(r'codex-arg0[A-Za-z0-9]+', relative.parts[2]) or
                        relative.name not in ('apply_patch', 'applypatch')):
                    cls._deny()
                if link.parent not in checked:
                    cls._aliases(home, link.parent, executable)
                    checked.add(link.parent)
        except OSError:
            cls._deny()

    @classmethod
    def _aliases(cls, home, directory, executable):
        # Pinned arg0 source creates exactly these two aliases and an empty lock.
        # tmp/session may be 0755; the intervening arg0-macos root must be private.
        for ancestor in (home, home / 'tmp', home / 'tmp/arg0-macos', directory):
            metadata = ancestor.lstat()
            if (not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.getuid() or
                    stat.S_IMODE(metadata.st_mode) & 0o022 or
                    stat.S_IMODE(metadata.st_mode) & 0o700 != 0o700 or
                    ancestor != ancestor.resolve(strict=True)):
                cls._deny()
            if ancestor in (home, home / 'tmp/arg0-macos') and stat.S_IMODE(metadata.st_mode) & 0o077:
                cls._deny()
        if {entry.name for entry in directory.iterdir()} != {'.lock', 'apply_patch', 'applypatch'}:
            cls._deny()
        lock = (directory / '.lock').lstat()
        if (not stat.S_ISREG(lock.st_mode) or lock.st_uid != os.getuid() or
                lock.st_nlink != 1 or lock.st_size != 0 or stat.S_IMODE(lock.st_mode) & 0o022):
            cls._deny()
        for name in ('apply_patch', 'applypatch'):
            alias = directory / name
            metadata = alias.lstat()
            if (not stat.S_ISLNK(metadata.st_mode) or metadata.st_uid != os.getuid() or
                    os.readlink(alias) != str(executable)):
                cls._deny()

    @staticmethod
    def _deny():
        raise EOSValidationError("Provider home contains unsupported startup links", "denied")
