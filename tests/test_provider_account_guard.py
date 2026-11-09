"""Provider-free account policy against disposable controller records."""
from dataclasses import replace
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import traceback
import unittest
from unittest.mock import Mock, patch

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest
from eos.core.provider_identity import ProviderIdentity
from eos.runtime.ledger import Ledger
from eos.runtime.provider_account_guard import ProviderAccountGuard


class ProviderAccountGuardTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch('subprocess.Popen', side_effect=AssertionError('unexpected process')))
        self.enterContext(patch('socket.socket', side_effect=AssertionError('unexpected network')))
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.ledger = Ledger(self.root / 'state')
        self.addCleanup(lambda: self.ledger.close())
        self.original = ProviderIdentity('codex-chatgpt', 'a' * 64, 'b' * 64, 'c' * 64)
        self.changed = replace(self.original, subject_sha256='d' * 64)
        self.approval = {'kind': 'decision', 'path': 'approval.md'}
        self.context = {'initiative_id': 'test', 'config_sha256': 'a' * 64, 'authority_refs': [self.approval]}
        self.snapshot = self.ledger.save_snapshot(self.root, 'eos.json', self.context)
        self.binding = {'principal_binding_id': 'enrolled-operator', 'scope': 'test', 'uid': os.getuid(),
                        'config_sha256': self.context['config_sha256'], 'approval_ref': self.approval}
        self.ledger.db.execute('INSERT INTO work VALUES(?,?,?,?,?,?)',
                               ('test', self.snapshot, 'blocked', 2, canonical(self.binding), None))
        self.ledger.event('test', 'enrolled', self.binding)
        receipt = self.observation('original', self.original)
        self.original_binding = {'profile_id': receipt['profile_id'], 'observation_id': receipt['observation_id'],
                                 'identity': receipt['identity'], 'authority': 'enrolled-local-operator-expectation-only',
                                 'verification': 'unverified'}
        self.ledger.event('test', 'provider-identity-bound', self.original_binding)
        self.observe = Mock(return_value=self.original)
        self.guard = ProviderAccountGuard(self.ledger, self.observe, revalidate=self.snapshot_payload)

    def snapshot_payload(self, snapshot_id):
        return self.ledger.snapshot(snapshot_id)['payload']

    def current(self):
        work = self.ledger.work('test')
        return {key: work[key] for key in ('snapshot_id', 'generation')}

    def observation(self, ident, identity, **changes):
        receipt = {'observation_id': ident, 'profile_id': 'private-profile', 'identity': identity.as_dict(),
                   **self.current(), 'principal_binding_id': self.binding['principal_binding_id'],
                   'configuration_sha256': 'b' * 64, 'executable_sha256': 'e' * 64,
                   'runtime_revision': 'same-runtime', **changes}
        self.ledger.event('test', 'provider-identity-observed', receipt)
        return receipt

    def reopen(self):
        self.ledger.close()
        self.ledger = Ledger(self.root / 'state', existing_only=True)
        self.guard = ProviderAccountGuard(self.ledger, self.observe, revalidate=self.snapshot_payload)

    def before(self, attempt_id='attempt:one', **changes):
        return self.guard.before('test', attempt_id=attempt_id, **(self.current() | changes))

    def dispatched(self, attempt_id='attempt:one'):
        self.ledger.db.execute('INSERT INTO attempts VALUES(?,?,?,?)', (attempt_id, 'test', 'dispatched', '{}'))
        self.ledger.db.execute("UPDATE work SET state='dispatched',generation=generation+2 WHERE initiative='test'")

    def after(self, before, **changes):
        return self.guard.after('test', before, **({'generation': self.current()['generation']} | changes))

    def propose(self, observation_id='replacement', **changes):
        return self.guard.propose_replacement('test', observation_id=observation_id, **(self.current() | changes))

    def confirm(self, proposal, **changes):
        arguments = {'observation_id': proposal['proposal']['observation_id'], **self.current(),
                     'proposal_sha256': proposal['proposal_sha256'], 'confirm': True}
        return self.guard.confirm_replacement('test', **(arguments | changes))

    def successor(self, *, verified=True, published=True, binding_sha256=None):
        attempt = 'verified-parent:' + str(self.current()['generation'])
        grant = {'principal_binding_id': self.binding['principal_binding_id']}
        request = {'attempt_id': attempt, 'grant': grant}
        result = {'attempt_id': attempt, 'outcome': 'completed'}
        self.ledger.db.execute('INSERT INTO attempts VALUES(?,?,?,?)',
                               (attempt, 'test', 'verified' if verified else 'result-received',
                                canonical({'request': request, 'result': result})))
        parent = self.current()['snapshot_id']
        transition = {'source_snapshot_id': parent, 'attempt_id': attempt, 'edge_id': 'next-role',
                      'binding_sha256': binding_sha256 or digest(self.binding),
                      'request_sha256': digest(request), 'result_sha256': digest(result)}
        successor = self.ledger.save_snapshot(self.root, 'eos.json', {**self.context, 'handover_transition': transition})
        if published:
            self.ledger.event('test', 'next-assignment', {'source_snapshot_id': parent, 'snapshot_id': successor,
                                                         'attempt_id': attempt, 'edge_id': 'next-role', 'grant': grant})
        self.ledger.db.execute("UPDATE work SET snapshot_id=?,generation=generation+1 WHERE initiative='test'", (successor,))
        return successor

    def test_pre_and_post_require_independent_callback_invocations_and_keep_generation(self):
        before_generation = self.current()['generation']
        before = self.before()
        self.assertEqual(before['identity'], self.original.as_dict())
        self.assertEqual(before['observation_id'], 'original')
        self.assertEqual(self.current()['generation'], before_generation)
        self.observe.assert_called_once_with('before', 'private-profile', 'attempt:one')
        with self.assertRaises(EOSValidationError):
            self.guard.require_after('test', 'attempt:one')
        self.dispatched()
        generation = self.current()['generation']
        result = self.after(before)
        self.assertEqual(result['before_sha256'], digest(before))
        self.assertEqual(result['generation'], generation)
        self.assertEqual(self.current()['generation'], generation)
        self.observe.assert_called_with('after', 'private-profile', 'attempt:one')
        self.assertEqual(self.observe.call_count, 2)
        self.reopen()
        self.assertEqual(self.guard.require_after('test', 'attempt:one'), result)
        for attempt in ('attempt:two', 'different'):
            with self.assertRaises(EOSValidationError):
                self.guard.require_after('test', attempt)
        with self.assertRaises(EOSValidationError):
            self.after(before)

    def test_precheck_refuses_wrong_full_tuple_unavailable_and_untrusted_shapes(self):
        for identity in (self.changed, replace(self.original, tenant_sha256='f' * 64),
                         replace(self.original, audience_sha256='f' * 64), None, self.original.as_dict()):
            with self.subTest(kind=type(identity)):
                self.observe.return_value = identity
                with self.assertRaises(EOSValidationError):
                    self.before()
        self.assertFalse(any(event['kind'].startswith('account-guard-') for event in self.ledger.export('test')['events']))

    def test_unconfirmed_stale_and_foreign_principal_fail_before_observation(self):
        with self.assertRaises(EOSValidationError):
            self.before(generation=self.current()['generation'] - 1)
        with patch('eos.runtime.provider_account_guard.os.getuid', return_value=os.getuid() + 1):
            with self.assertRaises(EOSValidationError):
                self.before()
        self.ledger.db.execute("DELETE FROM events WHERE kind='provider-identity-bound'")
        with self.assertRaises(EOSValidationError):
            self.before()
        self.observe.assert_not_called()

    def test_precheck_revalidates_generation_after_the_callback(self):
        def changed_during_precheck(*args):
            self.ledger.db.execute("UPDATE work SET generation=generation+1 WHERE initiative='test'")
            return self.original

        self.observe.side_effect = changed_during_precheck
        with self.assertRaisesRegex(EOSValidationError, 'authority is stale'):
            self.before()
        self.assertFalse(any(event['kind'] == 'account-guard-before' for event in self.ledger.export('test')['events']))

    def test_after_mismatch_is_terminal_across_restart_and_exact_replacement(self):
        before = self.before()
        self.dispatched()
        self.observe.return_value = self.changed
        with self.assertRaisesRegex(EOSValidationError, 'differs from the confirmed identity'):
            self.after(before)
        self.ledger.db.execute("UPDATE attempts SET state='outcome-uncertain' WHERE id='attempt:one'")
        self.ledger.db.execute("UPDATE work SET state='blocked',generation=generation+1 WHERE initiative='test'")
        self.observation('replacement', self.changed)
        proposal = self.propose()
        self.assertEqual(proposal['proposal']['previous_identity'], self.original.as_dict())
        generation = self.current()['generation']
        self.confirm(proposal)
        self.assertEqual(self.current()['generation'], generation)
        self.reopen()
        self.assertEqual(self.before('attempt:two')['identity'], self.changed.as_dict())
        with self.assertRaises(EOSValidationError):
            self.after(before)
        with self.assertRaises(EOSValidationError):
            self.guard.require_after('test', 'attempt:one')
        with self.assertRaises(EOSValidationError):
            self.confirm(proposal)
        events = self.ledger.export('test')['events']
        self.assertEqual([e['payload'] for e in events if e['kind'] == 'provider-identity-bound'], [self.original_binding])
        self.assertEqual([e['payload'] for e in events if e['kind'] == 'account-guard-before'][0], before)

    def test_postcheck_error_is_sanitised_and_attempt_cannot_be_rechecked(self):
        before = self.before()
        self.dispatched()
        self.observe.side_effect = RuntimeError('RAW_PRIVATE_VALUE')
        with self.assertRaisesRegex(EOSValidationError, 'Fresh account evidence is unavailable') as failure:
            self.after(before)
        self.assertNotIn('RAW_PRIVATE_VALUE', ''.join(traceback.format_exception(failure.exception)))
        self.assertNotIn('RAW_PRIVATE_VALUE', canonical(self.ledger.export('test')))
        self.observe.side_effect = None
        with self.assertRaises(EOSValidationError):
            self.after(before)
        with self.assertRaises(EOSValidationError):
            self.guard.require_after('test', 'attempt:one')

    def test_interrupted_postcheck_withholds_across_restart(self):
        before = self.before()
        self.dispatched()
        self.observe.side_effect = KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            self.after(before)
        self.reopen()
        with self.assertRaises(EOSValidationError):
            self.after(before)
        with self.assertRaises(EOSValidationError):
            self.guard.require_after('test', 'attempt:one')

    def test_stale_postcheck_and_tampered_precheck_cannot_release_output(self):
        before = self.before()
        self.dispatched()
        with self.assertRaises(EOSValidationError):
            self.after({**before, 'identity': self.changed.as_dict()})

        def changed_during_postcheck(*args):
            self.ledger.db.execute("UPDATE work SET generation=generation+1 WHERE initiative='test'")
            return self.original

        self.observe.side_effect = changed_during_postcheck
        with self.assertRaisesRegex(EOSValidationError, 'authority is stale'):
            self.after(before)
        with self.assertRaises(EOSValidationError):
            self.guard.require_after('test', 'attempt:one')

    def test_replacement_requires_exact_confirmation_current_observation_and_generation(self):
        self.observation('replacement', self.changed)
        proposal = self.propose()
        self.assertEqual(self.propose(), proposal)
        for changes in ({'confirm': False}, {'confirm': 1}, {'proposal_sha256': 'f' * 64},
                        {'generation': self.current()['generation'] + 1}):
            with self.subTest(changes=changes), self.assertRaises(EOSValidationError):
                self.confirm(proposal, **changes)
        self.ledger.event('test', 'provider-observation-failed', {'observation_id': 'later'})
        with self.assertRaises(EOSValidationError):
            self.confirm(proposal)
        self.assertEqual(self.before()['identity'], self.original.as_dict())

    def test_replacement_refuses_a_tampered_retained_proposal(self):
        self.observation('replacement', self.changed)
        proposal = self.propose()
        proposal['proposal']['schema_version'] = True
        self.ledger.db.execute("UPDATE events SET payload=? WHERE kind='account-guard-replacement-proposed'",
                               (canonical(proposal),))
        with self.assertRaisesRegex(EOSValidationError, 'Protected exact account proposal is unavailable'):
            self.confirm(proposal)
        self.assertEqual(self.before()['identity'], self.original.as_dict())

    def test_replacement_refuses_workspace_route_profile_or_runtime_changes(self):
        for index, (identity, fields) in enumerate((
            (replace(self.changed, tenant_sha256='f' * 64), {}),
            (replace(self.changed, audience_sha256='f' * 64), {}),
            (replace(self.changed, provider_id='another-provider'), {}),
            (self.changed, {'profile_id': 'other-profile'}),
            (self.changed, {'runtime_revision': 'other-runtime'}),
            (self.changed, {'configuration_sha256': 'f' * 64}),
        )):
            observation = f'candidate-{index}'
            self.observation(observation, identity, **fields)
            with self.subTest(fields=fields), self.assertRaisesRegex(EOSValidationError, 'keep the confirmed'):
                self.propose(observation)

    def test_verified_sequential_snapshots_inherit_expectation_but_not_replacement_candidates(self):
        self.observation('old-candidate', self.changed)
        earlier_proposal = self.propose('old-candidate')
        self.successor()
        current = self.successor()
        self.reopen()
        before = self.before()
        self.assertEqual(before['identity'], self.original.as_dict())
        self.assertEqual(before['snapshot_id'], current)
        with self.assertRaises(EOSValidationError):
            self.propose('old-candidate')
        with self.assertRaises(EOSValidationError):
            self.confirm(earlier_proposal)
        self.observation('replacement', self.changed)
        self.confirm(self.propose())
        self.observe.return_value = self.changed
        self.assertEqual(self.before('attempt:two')['identity'], self.changed.as_dict())

    def test_unrelated_unpublished_unverified_and_foreign_snapshots_cannot_inherit(self):
        unrelated = self.ledger.save_snapshot(self.root, 'eos.json', {**self.context, 'another_context': True})
        self.ledger.db.execute("UPDATE work SET snapshot_id=? WHERE initiative='test'", (unrelated,))
        with self.assertRaises(EOSValidationError):
            self.before()
        for changes in ({'published': False}, {'verified': False}, {'binding_sha256': 'f' * 64}):
            self.ledger.db.execute("UPDATE work SET snapshot_id=? WHERE initiative='test'", (self.snapshot,))
            self.successor(**changes)
            with self.subTest(changes=changes), self.assertRaises(EOSValidationError):
                self.before()
        self.observe.assert_not_called()
