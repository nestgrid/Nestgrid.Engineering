"""Protected operator-owned provider metadata; observations never grant execution."""
from datetime import datetime, timezone
from contextlib import contextmanager
import os
from pathlib import Path
import stat
import uuid

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads, digest
from eos.core.provider_identity import ProviderIdentity


class ProviderProfiles:
    @staticmethod
    def _failure_diagnostic(exc):
        """Constrain adapter evidence independently; never store arbitrary text."""
        value = getattr(exc, "metadata_diagnostic", None)
        allowed = {
            "reason": {"unsolicited-request", "auth-notification-refused", "startup-snapshot-invalid",
                       "startup-snapshot-mismatch", "startup-snapshot-unavailable"},
            "method_category": {"account-update", "rate-limits-update", "credential-refresh", "login-completed",
                                "gateway-auth-change", "mcp-oauth-login", "unknown"},
            "phase": {"initialize", "startup-account", "configuration", "features", "account-read-before", "session-list", "account-read-after"},
        }
        if (type(value) is not dict or value.keys() != allowed.keys() or
                any(type(value[key]) is not str or value[key] not in choices for key, choices in allowed.items())):
            return {}
        return {"diagnostic": {key: value[key] for key in allowed}}

    def __init__(self, service, *, probe=None, catalog=None, qualifier=None):
        self.service = service
        self.ledger = service.ledger
        from .composition import identity_provider
        self.adapter = identity_provider("codex",self.ledger.directory)
        self.probe = probe or self.adapter.probe
        from .adapters.codex_runtime_catalog import CodexRuntimeCatalog
        from .provider_revisions import ProviderRevisions
        self.revisions = ProviderRevisions(self, catalog or CodexRuntimeCatalog(), qualifier)

    @contextmanager
    def _operation_lock(self):
        try:
            import fcntl
        except ImportError as exc:
            raise EOSValidationError("Provider operations require the supported local lock facility", "unsupported-capability") from exc
        path=self.ledger.directory/'provider-operation.lock'
        fd=os.open(path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            self._private(path)
            try: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise EOSValidationError("Another provider operation is active", "denied") from exc
            yield
        finally:
            os.close(fd)  # OS-owned lease; no saved PID is used after restart.

    def _actor(self, initiative, *, mutate=False):
        work=self.ledger.work(initiative)
        context=self.service._snapshot(work["snapshot_id"])
        binding=loads(work["binding"]) if work["binding"] else None
        if (not binding or binding["uid"] != os.getuid() or binding["scope"] != initiative or
                binding["config_sha256"] != context["config_sha256"] or context["mode"] == "fixture"):
            raise EOSValidationError("Enrolled current operator required for provider metadata", "denied")
        if mutate and (work["state"] not in {"blocked","ready"} or work["question"] or
                self.ledger.db.execute("SELECT 1 FROM attempts WHERE initiative=?",(initiative,)).fetchone()):
            raise EOSValidationError("Provider metadata change requires idle unreconciled-attempt-free work", "denied")
        return work, context, binding

    def _events(self, initiative):
        return [{"kind":r["kind"],"sequence":r["sequence"],"payload":loads(r["payload"])} for r in self.ledger.db.execute(
            "SELECT sequence,kind,payload FROM events WHERE initiative=? AND kind LIKE 'provider-%' ORDER BY sequence",(initiative,))]

    @staticmethod
    def _private(path, directory=False):
        if path != path.resolve(strict=True) or path.is_symlink():
            raise EOSValidationError("Provider path changed or is unsafe", "denied")
        st=path.stat()
        if (st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode)&0o077 or
                (not path.is_dir() if directory else not path.is_file())):
            raise EOSValidationError("Provider paths must remain private to the operator", "denied")

    def _stored_profile(self, initiative):
        work,ctx,binding=self._actor(initiative)
        records=[e["payload"] for e in self._events(initiative) if e["kind"]=="provider-profile-prepared"]
        if len(records)!=1: raise EOSValidationError("A single prepared provider profile is required", "unavailable")
        updates = [e for e in self._events(initiative) if e["kind"] == "provider-profile-update-started"]
        completions = {e["payload"]["repair_id"] for e in self._events(initiative)
                       if e["kind"] == "provider-profile-update-completed"}
        if any(e["payload"]["repair_id"] not in completions for e in updates):
            raise EOSValidationError("Provider update is pending; explicit reconciliation required", "unavailable")
        revised = [e["payload"] for e in self._events(initiative) if e["kind"] == "provider-profile-updated"]
        p=revised[-1] if revised else records[0]
        if (p["schema_version"]!=1 or p["snapshot_id"]!=work["snapshot_id"] or
                p["principal_binding_id"]!=binding["principal_binding_id"] or p["uid"]!=os.getuid()):
            raise EOSValidationError("Provider profile authority changed", "conflicting-authority")
        return p

    def _profile(self, initiative):
        base = self._stored_profile(initiative)
        p, _, _, _, qualification = self.revisions.current(initiative, base)
        runtime = self.revisions.catalog.get(qualification['descriptor_id']) if qualification else None
        if runtime:
            self.revisions.catalog.check_executable(runtime, p['executable'])
        return self.adapter.validate(p, runtime=runtime)

    def _advance(self, initiative, generation, kind, payload, *, also=()):
        with self.ledger.transaction():
            if self.ledger.work(initiative)["generation"]!=generation:
                raise EOSValidationError("Provider operation invalidated by concurrent work", "conflicting-authority")
            self.ledger.event(initiative,kind,payload)
            for extra_kind, extra_payload in also:
                self.ledger.event(initiative,extra_kind,extra_payload)
            self.ledger.db.execute("UPDATE work SET generation=generation+1 WHERE initiative=?",(initiative,))

    def prepare(self, initiative, executable):
        with self._operation_lock():
            return self._prepare(initiative,executable)

    def _prepare(self, initiative, executable):
        work,ctx,actor=self._actor(initiative,mutate=True)
        records=self._events(initiative)
        if any(e["kind"]=="provider-profile-prepared" for e in records):
            p,_=self._profile(initiative)
            if str(Path(executable).resolve(strict=True))!=p["executable"]:
                raise EOSValidationError("Existing provider profile cannot be replaced", "denied")
            return self.status(initiative)
        p=self.adapter.prepare(executable,work["snapshot_id"],actor["principal_binding_id"])
        self._advance(initiative,work["generation"],"provider-profile-prepared",p)
        return self.status(initiative)

    def status(self, initiative):
        work, _, _ = self._actor(initiative)
        records=self._events(initiative)
        profiles=[e["payload"] for e in records if e["kind"]=="provider-profile-prepared"]
        base={"schema_version":1,"genuine_dispatch_enabled":False,"control_verification_complete":False,
              "identity_verification":"unverified"}
        if not profiles: return {**base,"state":"profile-not-prepared"}
        stored = self._stored_profile(initiative)
        p, revision, cutoff, transition, qualification = self.revisions.current(initiative, stored)
        runtime = self.revisions.catalog.get(qualification['descriptor_id']) if qualification else None
        changed = False
        try:
            self._profile(initiative)
        except EOSValidationError as exc:
            if exc.code != 'unsupported-capability' or 'executable' not in str(exc).lower():
                raise
            # Read-only diagnosis validates retained content, not the changed
            # executable. It cannot be used as native admission.
            descriptor = runtime or self.revisions.catalog.predecessor(p)
            self.adapter.predecessor_content(p, descriptor)
            changed = True
        recent_records = [e for e in records if e['sequence'] > cutoff]
        observations=[e for e in recent_records if e["kind"]=="provider-identity-observed"]
        if any(not self.revisions.receipt_matches(p, revision, e['payload'], legacy=cutoff == 0) for e in observations):
            raise EOSValidationError('Observation belongs to another runtime revision', 'denied')
        binds=[e for e in recent_records if e["kind"]=="provider-identity-bound"]
        last_bind=binds[-1] if binds else None
        expected=last_bind["payload"]["identity"] if last_bind else None
        recent=[e for e in recent_records if e["sequence"]>(last_bind["sequence"] if last_bind else 0)]
        drift=any(e["kind"]=="provider-identity-drifted" for e in recent)
        lifecycle=[e for e in recent_records if e["kind"] in {"provider-observation-started","provider-identity-observed","provider-observation-failed","provider-observation-reconciled"}]
        last=lifecycle[-1] if lifecycle else None
        state="identity-observed-unbound" if observations else "identity-unobserved"
        if expected: state="expected-bound-metadata-only"
        if drift: state="identity-drifted"
        if last and last["kind"]=="provider-observation-started": state="observation-uncertain"
        elif last and last["kind"] in {"provider-observation-failed","provider-observation-reconciled"}: state="identity-unavailable" if not drift else "identity-drifted"
        latest = observations[-1]['payload'] if observations else None
        operation_pending = False
        try:
            self.revisions._pending(records)
        except EOSValidationError as exc:
            if exc.code != 'unavailable':
                raise
            operation_pending = True
        from .adapters.codex_policy import PINNED_HELPER_SHA256
        observed_seal = None
        if changed:
            path = Path(p['executable'])
            try:
                if path == path.resolve(strict=True) and path.is_file():
                    observed_seal = self.adapter._sha(path)
            except OSError:
                pass
        return {**base,"state":'executable-changed' if changed else state,"profile_id":p["profile_id"],**self.adapter.public(p),
                'runtime_revision': revision, 'runtime_executable_sha256': p['executable_sha256'],
                'observed_changed_executable_sha256': observed_seal, 'worker_executable_sha256': PINNED_HELPER_SHA256,
                'last_transition': transition, 'runtime_qualification_scope': qualification['scope'] if qualification else None,
                'native_eligible': not changed and not operation_pending and work['state'] in {'ready', 'blocked'} and
                    not work['question'] and not self.ledger.db.execute('SELECT 1 FROM attempts WHERE initiative=?', (initiative,)).fetchone() and
                    (not qualification or qualification['scope'] == 'native-account-free'),
                'runtime_operation_pending': operation_pending,
                'worker_eligibility': 'unverified-and-disabled',
                'historical_observation_count': sum(e['kind'] == 'provider-identity-observed' for e in records if e['sequence'] <= cutoff) + (len(observations) if changed else 0),
                "expected_identity":expected,"latest_observation":None if changed else latest,
                "last_operation":last["kind"] if last else None,
                "latest_failure":last["payload"] if last and last["kind"]=="provider-observation-failed" else None,
                "pending_observation_id":last["payload"]["observation_id"] if state=="observation-uncertain" else None}

    def observe(self, initiative, profile_id, *, confirm=False, reconcile=False):
        with self._operation_lock():
            return self._observe(initiative,profile_id,confirm=confirm,reconcile=reconcile)

    def _observe(self, initiative, profile_id, *, confirm=False, reconcile=False):
        work,ctx,actor=self._actor(initiative,mutate=True)
        self.revisions._pending(self._events(initiative))
        p,cfg=self._profile(initiative)
        _, _, _, _, qualification = self.revisions.current(initiative, self._stored_profile(initiative))
        if qualification and qualification['scope'] == 'offline-conformance':
            from .adapters.codex_account_probe import CodexAccountProbe
            if isinstance(self.probe, CodexAccountProbe):
                raise EOSValidationError('Offline qualification cannot admit native observation', 'unsupported-capability')
        if not confirm or p["profile_id"]!=profile_id:
            raise EOSValidationError("Explicit current profile observation confirmation required", "denied")
        state=self.status(initiative)
        if state["state"]=="observation-uncertain":
            if not reconcile: raise EOSValidationError("Inspect interrupted metadata effects before explicit reconciliation", "denied")
            self._advance(initiative,work["generation"],"provider-observation-reconciled",
                          {"observation_id":state["pending_observation_id"],"effects_not_attested":True})
            work=self.ledger.work(initiative)
        elif reconcile:
            raise EOSValidationError("No interrupted metadata observation to reconcile", "denied")
        ident=uuid.uuid4().hex
        self._advance(initiative,work["generation"],"provider-observation-started",{"observation_id":ident,"profile_id":profile_id})
        generation=work["generation"]+1
        def current():
            fresh,_,_=self._actor(initiative,mutate=True)
            self._profile(initiative)
            if fresh["generation"]!=generation: raise EOSValidationError("Provider observation changed concurrently", "conflicting-authority")
        try:
            result=self.probe.observe(p,cfg,revalidate=current)
            current()
            identity=ProviderIdentity(**result["identity"]).as_dict()
            if identity["provider_id"]!=self.adapter.provider_id:
                raise EOSValidationError("Observation belongs to another provider", "denied")
            # Ignore any additional data from a trusted transport/test port.
            receipt={"observation_id":ident,"profile_id":profile_id,"identity":identity,
                "generation":generation+1,
                "snapshot_id":p["snapshot_id"],"principal_binding_id":actor["principal_binding_id"],
                "configuration_sha256":p["configuration_sha256"],"executable_sha256":p["executable_sha256"],
                "observed_at":datetime.now(timezone.utc).isoformat(),"method":"native-metadata-only",
                "verification":"unverified"}
            if qualification:
                receipt['runtime_revision'] = state['runtime_revision']
            # Preserve only bounded provenance, never account responses or diagnostics.
            for key in ("argv_sha256","effective_config_sha256","feature_registry_sha256"):
                value=result.get(key)
                if isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value):
                    receipt[key]=value
            expected=state["expected_identity"]
            extra=[("provider-identity-drifted",{"observation_id":ident,"profile_id":profile_id})] if expected and identity!=expected else []
            self._advance(initiative,generation,"provider-identity-observed",receipt,also=extra)
        except BaseException as exc:
            with self.ledger.transaction():
                code=getattr(exc,"code","unavailable")
                stage=getattr(exc,"metadata_stage","unknown")
                self.ledger.event(initiative,"provider-observation-failed",{"observation_id":ident,"profile_id":profile_id,
                    "failure":code if code in {"denied","unavailable","protocol-error","conflicting-authority","unsupported-capability"} else "unavailable",
                    "stage":stage if stage in {"startup","configuration","account","sessions","shutdown","revalidation","identity"} else "unknown",
                    "verification":"unverified", **self._failure_diagnostic(exc)})
            if isinstance(exc,(KeyboardInterrupt,SystemExit)): raise
            raise EOSValidationError("Provider identity observation unavailable; expected binding retained", "unavailable") from exc
        return self.status(initiative)

    def bind(self, initiative, profile_id, observation_id, *, confirm=False, reconcile=False):
        with self._operation_lock():
            return self._bind(initiative,profile_id,observation_id,confirm=confirm,reconcile=reconcile)

    def _bind(self, initiative, profile_id, observation_id, *, confirm=False, reconcile=False):
        work,_,_=self._actor(initiative,mutate=True)
        self.revisions._pending(self._events(initiative))
        p,_=self._profile(initiative);state=self.status(initiative)
        latest=state["latest_observation"]
        if (not confirm or profile_id!=p["profile_id"] or not latest or latest["observation_id"]!=observation_id or
                state["last_operation"]!="provider-identity-observed" or latest["generation"]!=work["generation"] or
                not self.revisions.receipt_matches(p, state['runtime_revision'], latest,
                    legacy=state['last_transition'] is None)):
            raise EOSValidationError("Current successful metadata and explicit operator binding required", "denied")
        if state["expected_identity"] and not reconcile:
            raise EOSValidationError("Expected identity replacement requires explicit trusted reconciliation", "denied")
        if reconcile and not state["expected_identity"]:
            raise EOSValidationError("No expected identity to reconcile", "denied")
        self._advance(initiative,work["generation"],"provider-identity-bound",{
            "profile_id":profile_id,"observation_id":observation_id,"identity":latest["identity"],
            "authority":"enrolled-local-operator-expectation-only","verification":"unverified"})
        return self.status(initiative)


    def update(self, initiative, profile_id, *, confirm=False, snapshot_id=None, reconcile=False):
        from .provider_profile_update import ProviderProfileUpdate
        with self._operation_lock():
            return ProviderProfileUpdate(self).run(initiative, profile_id, confirm=confirm,
                snapshot_id=snapshot_id, reconcile=reconcile)

    def qualify(self, initiative, profile_id, descriptor_id, *, confirm=False):
        return self.revisions.qualify(initiative, profile_id, descriptor_id, confirm=confirm)

    def backup(self, initiative, profile_id, *, confirm=False):
        return self.revisions.backup(initiative, profile_id, confirm=confirm)

    def transition_preview(self, initiative, profile_id, descriptor_id, qualification_id, backup_path):
        return self.revisions.preview(initiative, profile_id, descriptor_id, qualification_id, backup_path)

    def transition(self, initiative, preview, *, confirm=False):
        return self.revisions.transition(initiative, preview, confirm=confirm)

    def transition_file(self, initiative, path, *, confirm=False):
        return self.revisions.transition_file(initiative, path, confirm=confirm)
