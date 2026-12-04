"""Offline native startup-layout regressions; no provider or credentials."""
import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.runtime.adapters.codex_provider_profile import CodexProviderProfile


class ProviderHomeTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix='eos-native-home-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.controller = self.root / 'controller'
        self.controller.mkdir(mode=0o700)
        self.executable = self.root / 'never-executed-provider'
        self.executable.write_bytes(b'not an executable; metadata fixture only')
        self.pin = patch('eos.runtime.adapters.codex_provider_profile.PINNED_HELPER_SHA256',
                         hashlib.sha256(self.executable.read_bytes()).hexdigest())
        self.pin.start(); self.addCleanup(self.pin.stop)
        self.adapter = CodexProviderProfile(self.controller)
        self.profile = self.adapter.prepare(self.executable, 'snapshot', 'principal')
        self.home = Path(self.profile['home'])
        (self.home / 'tmp').mkdir(mode=0o755)
        (self.home / 'tmp/arg0-macos').mkdir(mode=0o700)
        self.session = self.home / 'tmp/arg0-macos/codex-arg0xcjCjb'
        self.make_session(self.session)

    def make_session(self, session):
        session.mkdir(mode=0o755)
        (session / '.lock').touch(mode=0o644)
        for name in ('apply_patch', 'applypatch'):
            (session / name).symlink_to(self.executable)

    def denied(self, message='startup links'):
        with patch('subprocess.Popen') as launch:
            with self.assertRaisesRegex(EOSValidationError, message):
                self.adapter.validate(self.profile)
        launch.assert_not_called()

    def test_native_pairs_validate_without_launch_or_mutation(self):
        self.make_session(self.session.parent / 'codex-arg0Second')
        original = (self.home / 'config.toml').read_bytes()
        with patch('subprocess.Popen') as launch:
            actual, _ = self.adapter.validate(self.profile)
        launch.assert_not_called()
        self.assertEqual(actual, self.profile)
        self.assertEqual((self.home / 'config.toml').read_bytes(), original)
        self.assertTrue((self.session / 'apply_patch').is_symlink())

    def test_altered_relative_chained_and_dangling_targets_refuse(self):
        alias = self.session / 'apply_patch'
        intermediate = self.root / 'intermediate'
        intermediate.symlink_to(self.executable)
        for target in (self.root / 'missing', intermediate, Path(os.path.relpath(self.executable, self.session))):
            with self.subTest(target=target):
                alias.unlink(); alias.symlink_to(target)
                self.denied()

    def test_extra_alias_missing_pair_and_regular_replacement_refuse(self):
        extra = self.session / 'extra'
        extra.symlink_to(self.executable); self.denied(); extra.unlink()
        alias = self.session / 'applypatch'
        alias.unlink(); self.denied()
        alias.write_text('not an alias'); self.denied()

    def test_aliases_outside_exact_namespace_refuse(self):
        moved = self.session.parent / 'unrecognised'
        self.session.rename(moved); self.denied(); moved.rename(self.session)
        link = self.home / 'other-link'
        link.symlink_to(self.executable); self.denied(); link.unlink()
        self.session.parent.rename(self.home / 'tmp/arg0-linux'); self.denied()

    def test_unsafe_ancestors_and_linked_directory_refuse(self):
        for directory, mode in ((self.home / 'tmp', 0o777), (self.session, 0o775),
                                (self.session.parent, 0o755)):
            with self.subTest(directory=directory):
                before = directory.stat().st_mode & 0o777
                directory.chmod(mode); self.denied(); directory.chmod(before)
        outside = self.root / 'moved'
        self.session.rename(outside); self.session.symlink_to(outside, target_is_directory=True)
        self.denied()

    def test_unexpected_owners_refuse_even_when_modes_are_safe(self):
        real = Path.lstat
        for target in (self.session, self.session / 'apply_patch', self.session / '.lock'):
            def metadata(path, *, _target=target):
                result = real(path)
                if path == _target:
                    fields = list(result); fields[4] = os.getuid() + 1
                    return os.stat_result(fields)
                return result
            with self.subTest(target=target), patch.object(Path, 'lstat', metadata):
                self.denied()

    def test_lock_missing_nonempty_hardlinked_or_symlinked_refuses(self):
        lock = self.session / '.lock'
        lock.unlink(); self.denied()
        lock.write_bytes(b'nonempty'); self.denied(); lock.unlink()
        other = self.root / 'lock'; other.touch()
        os.link(other, lock); self.denied(); lock.unlink()
        lock.symlink_to(other); self.denied()

    def test_file_credentials_refuse_without_opening_contents(self):
        auth = self.home / 'auth.json'
        for kind in ('file', 'directory', 'link', 'nested'):
            with self.subTest(kind=kind):
                target = self.session / 'auth.json' if kind == 'nested' else auth
                if kind == 'directory': target.mkdir()
                elif kind == 'link': target.symlink_to(self.root / 'nonexistent-credential')
                else: target.write_text('synthetic forbidden credential')
                real_read = Path.read_bytes
                def read(path):
                    self.assertNotEqual(path.name, 'auth.json')
                    return real_read(path)
                with patch.object(Path, 'read_bytes', read):
                    self.denied('file credentials')
                if target.is_dir(): target.rmdir()
                else: target.unlink()

    def test_existing_configuration_and_executable_seals_still_refuse(self):
        config = self.home / 'config.toml'
        original = config.read_bytes()
        config.write_bytes(b'changed'); self.denied('configuration changed')
        config.write_bytes(original)
        self.executable.write_bytes(b'changed'); self.denied('executable changed')
