"""Bounded native fixture inventory, including permitted arg0 link metadata."""
import os
from pathlib import Path
import re
import stat

from eos.core.errors import EOSValidationError
from . import codex_qualification_files as artifacts
from .codex_provider_home import CodexProviderHome


def snapshot(root, check, executable):
    root = Path(root)
    parent = root / 'methods' / check
    home = parent / 'home'
    result = {}
    pending = [home, parent / 'scratch']
    schema_files, schema_bytes, entries = 0, 0, 0
    while pending:
        directory = pending.pop()
        mode = directory.lstat()
        if (not stat.S_ISDIR(mode.st_mode) or mode.st_uid != os.getuid() or
                stat.S_IMODE(mode.st_mode) & 0o077 or directory != directory.resolve(strict=True)):
            raise EOSValidationError('Unsafe native fixture directory', 'denied')
        result[directory.relative_to(root).as_posix()] = {'type': 'directory', 'mode': stat.S_IMODE(mode.st_mode)}
        for child in directory.iterdir():
            entries += 1
            relative = child.relative_to(home) if child.is_relative_to(home) else None
            parts = relative.parts if relative is not None else ()
            if entries > 2048 or len(parts) > 16 or not parts:
                raise EOSValidationError('Unexpected or excessive native fixture output', 'denied')
            metadata = child.lstat()
            key = child.relative_to(root).as_posix()
            in_schema = check == 'public-schema' and parts[0] == 'schema'
            in_alias = parts[:2] == ('tmp', 'arg0-macos')
            if stat.S_ISDIR(metadata.st_mode):
                if not (parts in [('tmp',), ('tmp', 'arg0-macos')] or in_schema or
                        in_alias and len(parts) == 3 and re.fullmatch(r'codex-arg0[A-Za-z0-9]+', child.name)):
                    raise EOSValidationError('Unexpected native fixture directory', 'denied')
                pending.append(child)
            elif stat.S_ISLNK(metadata.st_mode):
                if not in_alias or len(parts) != 4:
                    raise EOSValidationError('Unexpected native fixture link', 'denied')
                CodexProviderHome._aliases(home, child.parent, Path(executable))
                result[key] = {'type': 'symlink', 'target': os.readlink(child)}
            else:
                if not (parts == ('config.toml',) or in_schema and child.suffix == '.json' or
                        in_alias and len(parts) == 4 and child.name == '.lock'):
                    raise EOSValidationError('Unexpected native fixture file', 'denied')
                raw = artifacts.read(root, key)
                if child.name == '.lock' and (raw or not in_alias):
                    raise EOSValidationError('Invalid native alias lock', 'denied')
                result[key] = {'type': 'file', 'bytes': len(raw), 'sha256': artifacts.sha(raw)}
                if in_schema:
                    schema_files += 1; schema_bytes += len(raw)
                    if schema_files > 1024 or schema_bytes > 8_388_608:
                        raise EOSValidationError('Native schema output exceeds limit', 'denied')
    # Even an empty/malformed alias directory must meet the complete-pair rule.
    alias_root = home / 'tmp/arg0-macos'
    if alias_root.exists():
        for session in alias_root.iterdir():
            CodexProviderHome._aliases(home, session, Path(executable))
    return result
