"""Inert known-build admission oracles; no installed provider or account access."""
import copy
import hashlib
import json
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from eos.core.errors import EOSValidationError
from eos.runtime.adapters import codex_fixture_candidate as candidate
from eos.runtime.adapters import codex_execution_fixture as execution
from eos.runtime.adapters import codex_runtime_fixture as shared
from tests import test_execution_fixture as execution_tests
from tests import test_native_runtime_fixture as native_tests


class FixtureCandidateTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.helper = self.root / 'inert-current-build'
        self.helper.write_bytes(b'Inert current-build bytes; never execute.'); self.helper.chmod(0o700)
        self.target = candidate.CodexRuntimeCatalog().get(candidate.CURRENT_DESCRIPTOR)
        self.target.update(executable_sha256=self.sha(self.helper), platform=sys.platform,
                           architecture=platform.machine())

    @staticmethod
    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def known_current(self):
        # Only the fixed catalogue entry is replaced, never an input-supplied pin.
        def get(identifier):
            self.assertEqual(identifier, candidate.CURRENT_DESCRIPTOR)
            return copy.deepcopy(self.target)
        return patch.object(candidate.CodexRuntimeCatalog, 'get', side_effect=get)

    def plan(self):
        return {'helper': str(self.helper), 'helper_sha256': self.sha(self.helper),
                'candidate': candidate.fixture_candidate(self.helper)}

    def test_current_descriptor_is_conformance_only_and_never_launches(self):
        with self.known_current(), patch('subprocess.Popen') as launch:
            plan = self.plan()
            selected = candidate.validate_fixture_candidate(plan)
        launch.assert_not_called()
        self.assertEqual(selected['descriptor_id'], candidate.CURRENT_DESCRIPTOR)
        self.assertEqual(selected['scope'], 'synthetic-conformance')
        self.assertIs(selected['genuine_dispatch_enabled'], False)
        self.assertIs(selected['control_verification_complete'], False)

    def test_missing_binding_is_legacy_only(self):
        plan = {'helper': str(self.helper), 'helper_sha256': self.sha(self.helper)}
        with patch.object(candidate, 'PINNED_HELPER_SHA256', self.sha(self.helper)):
            self.assertEqual(candidate.validate_fixture_candidate(plan)['descriptor_id'], candidate.LEGACY_DESCRIPTOR)
        with self.known_current(), self.assertRaisesRegex(EOSValidationError, 'exact prepared binding'):
            candidate.validate_fixture_candidate(plan)

    def test_rehashed_or_self_asserted_binding_cannot_promote_or_change_candidate(self):
        with self.known_current():
            original = self.plan()
            for key, value in [('scope', 'verified'), ('descriptor_id', 'unassessed'),
                               ('genuine_dispatch_enabled', True), ('schema_version', True),
                               ('unapproved', 'extra')]:
                with self.subTest(key=key):
                    plan = copy.deepcopy(original); plan['candidate'][key] = value
                    with self.assertRaises(EOSValidationError): candidate.validate_fixture_candidate(plan)
            plan = copy.deepcopy(original); plan['helper_sha256'] = '0' * 64
            with self.assertRaises(EOSValidationError): candidate.validate_fixture_candidate(plan)
            self.helper.write_bytes(b'Changed inert bytes')
            plan = copy.deepcopy(original); plan['helper_sha256'] = self.sha(self.helper)
            with self.assertRaises(EOSValidationError): candidate.validate_fixture_candidate(plan)

    def test_unknown_bytes_refuse_before_fixture_or_listener_creation(self):
        with patch.object(execution.tempfile, 'mkdtemp') as create, patch.object(execution, 'HTTPServer') as listen, patch('subprocess.Popen') as launch:
            with self.assertRaises(EOSValidationError): execution.prepare_execution_fixture(self.helper)
        create.assert_not_called(); listen.assert_not_called(); launch.assert_not_called()

    def test_unsafe_path_and_unsupported_platform_refuse(self):
        link = self.root / 'link'; link.symlink_to(self.helper)
        with self.known_current():
            with self.assertRaises(EOSValidationError): candidate.fixture_candidate(link)
            self.helper.chmod(0o722)
            with self.assertRaises(EOSValidationError): candidate.fixture_candidate(self.helper)
            self.helper.chmod(0o700); self.target['platform'] = 'unsupported-host'
            with self.assertRaises(EOSValidationError): candidate.fixture_candidate(self.helper)

    def test_standalone_current_plan_rejects_candidate_tamper_before_transport(self):
        oracle = execution_tests.ExecutionFixtureTests(methodName='runTest'); oracle.setUp(); self.addCleanup(oracle.doCleanups)
        self.helper = oracle.helper; self.helper.chmod(0o700)
        self.target['executable_sha256'] = self.sha(self.helper)
        with self.known_current(), patch.object(candidate, 'PINNED_HELPER_SHA256', '58a91f6ea19bea477ae3a2ec48d619f0039afe75d3476260747e11d201fa7cea'), patch('subprocess.Popen') as launch:
            plan = oracle.plan()
            self.assertEqual(plan['candidate']['descriptor_id'], candidate.CURRENT_DESCRIPTOR)
            execution._validate(plan)
            plan['candidate']['scope'] = 'verified'
            (Path(plan['fixture_root']) / 'plan.json').write_text(json.dumps(plan))
            with patch.object(execution, 'HTTPServer') as listen:
                with self.assertRaises(EOSValidationError): execution.execute_execution_fixture(plan)
            listen.assert_not_called()
        launch.assert_not_called()

    def test_shared_current_plan_is_sealed_before_transport(self):
        oracle = native_tests.NativeRuntimeFixtureTests(methodName='runTest'); oracle.setUp(); self.addCleanup(oracle.doCleanups)
        self.helper = oracle.helper; self.target['executable_sha256'] = self.sha(self.helper)
        with self.known_current(), patch.object(candidate, 'PINNED_HELPER_SHA256', '58a91f6ea19bea477ae3a2ec48d619f0039afe75d3476260747e11d201fa7cea'), patch('subprocess.Popen') as launch:
            plan = oracle.plan()
            self.assertEqual(plan['candidate']['descriptor_id'], candidate.CURRENT_DESCRIPTOR)
            shared._validate(plan)
            del plan['candidate']
            (Path(plan['fixture_root']) / 'plan.json').write_text(json.dumps(plan))
            with patch.object(shared, 'HTTPServer') as listen:
                with self.assertRaises(EOSValidationError): shared.execute_runtime_fixture(plan)
            listen.assert_not_called()
        launch.assert_not_called()
