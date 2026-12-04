"""Offline refusal tests for the operator-only observation harness."""
import importlib.util
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from tests import native_working_files_observation as observation


class NativeWorkingFilesObservationTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.cwd = self.root / "work"
        self.home = self.root / "home"
        self.cwd.mkdir(mode=0o700)
        self.home.mkdir(mode=0o700)

    def test_ambient_project_and_managed_configuration_fail_before_launch(self):
        with patch.object(observation, "managed_configuration_present", return_value=True):
            with self.assertRaisesRegex(ValueError, "Forced Codex preferences"):
                observation.startup_admission(self.cwd, self.home)
        (self.cwd / ".codex").mkdir()
        with patch.object(observation, "managed_configuration_present", return_value=False):
            with self.assertRaisesRegex(ValueError, "Ambient project"):
                observation.startup_admission(self.cwd, self.home)

    def test_profile_state_is_refused_even_when_ambient_configuration_is_clear(self):
        (self.home / ".env").write_text("FIXTURE_ONLY=1\n")
        with patch.object(observation, "managed_configuration_present", return_value=False):
            with self.assertRaisesRegex(ValueError, "not empty and private"):
                observation.startup_admission(self.cwd, self.home)

    def test_packet_refuses_stale_or_replayed_admission(self):
        path = Path(__file__).resolve().parents[1] / "scripts/check-eos-native-working-files.py"
        spec = importlib.util.spec_from_file_location("native_packet_entry", path)
        entry = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(entry)
        archive = self.root / "fixture.pyz"
        archive.write_bytes(b"offline archive stand-in")
        archive.chmod(0o600)
        manifest = self.root / "manifest.json"
        python = Path(sys.executable).resolve()
        manifest.write_text(json.dumps({"schema_version": 1, "packet": str(self.root),
            "archive_sha256": entry.sha(archive), "python": str(python), "python_sha256": entry.sha(python),
            "uid": os.getuid(), "source_revision": "offline", "runtime_manifest_sha256": "b" * 64}))
        manifest.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "manifest seal"):
            entry.claim(archive, "a" * 64)
        self.assertFalse((self.root / "run").exists())
        evidence, runtime_seal = entry.claim(archive, entry.sha(manifest))
        self.assertEqual(runtime_seal, "b" * 64)
        receipt = evidence / "claim.json"
        before = receipt.read_bytes()
        with self.assertRaises(FileExistsError):
            entry.claim(archive, entry.sha(manifest))
        self.assertEqual(receipt.read_bytes(), before)

    def test_dependency_drift_refuses_before_listener_or_native_preflight(self):
        with (patch.object(observation.CodexInitialQualification, "prepare",
                           return_value={"executable": "/unused"}),
              patch.object(observation, "inspect_runtime", return_value={"files": {"changed": "digest"}}),
              patch.object(observation.socket, "socket") as listener,
              patch.object(observation, "invoke_preflight") as native,
              redirect_stdout(StringIO()) as output):
            self.assertEqual(observation.observe(self.root, "b" * 64), 2)
        listener.assert_not_called()
        native.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())["failure_layer"], "runtime-inventory")
