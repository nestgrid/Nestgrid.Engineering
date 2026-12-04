"""Exact prepared-only provider repair; no bootstrap or general authority refresh."""
import os
import uuid

from eos.core.errors import EOSValidationError
from eos.core.json_records import loads, digest
from eos.core.metadata import current_metadata


class ProviderProfileUpdate:
    def __init__(self, profiles):
        self.profiles = profiles
        self.service = profiles.service
        self.ledger = profiles.ledger
        self.adapter = profiles.adapter

    def _eligible(self, initiative, *, allow_paused=False):
        work = self.ledger.work(initiative)
        old = self.ledger.snapshot(work["snapshot_id"])
        binding = loads(work["binding"]) if work["binding"] else None
        ctx = old["payload"]
        if (old["root"] != str(self.service.root) or ctx["mode"] != "repository" or
                not binding or binding["uid"] != os.getuid() or binding["scope"] != initiative or
                binding["config_sha256"] != ctx["config_sha256"] or
                work["state"] not in ({"blocked", "ready", "paused"} if allow_paused else {"blocked", "ready"}) or work["question"] or
                self.ledger.db.execute("SELECT 1 FROM attempts WHERE initiative=?", (initiative,)).fetchone() or
                self.ledger.db.execute("SELECT 1 FROM decisions WHERE initiative=?", (initiative,)).fetchone()):
            raise EOSValidationError("Prepared idle instance and its existing operator are required", "denied")
        events = self.profiles._events(initiative)
        if any(e["kind"].startswith(("provider-observation-", "provider-identity-")) for e in events):
            raise EOSValidationError("Observed identity cannot be reset by configuration repair", "denied")
        return work, old, binding, events

    def _target(self, old, ident, binding):
        new = self.service._snapshot(ident)
        before = old["payload"]
        target = self.ledger.snapshot(ident)
        if (target["root"] != old["root"] or target["config_path"] != old["config_path"] or
                new["configuration"] != before["configuration"] or new["config_sha256"] != before["config_sha256"] or
                new["initiative_id"] != before["initiative_id"] or new["mode"] != before["mode"]):
            raise EOSValidationError("Profile repair cannot change configuration or permissions", "conflicting-authority")
        route_path = before["configuration"]["routing_source"]
        for key in ("next_role", "next_profile", "binding", "state", "approval_required"):
            if new["route"].get(key) != before["route"].get(key):
                raise EOSValidationError("Profile repair cannot change workflow owner or gate state", "conflicting-authority")
        old_refs = {r["path"]: r for r in before["authority_refs"]}
        new_refs = {r["path"]: r for r in new["authority_refs"]}
        if old_refs.keys() != new_refs.keys() or before["source_content"].keys() != new["source_content"].keys():
            raise EOSValidationError("Profile repair cannot add authority", "conflicting-authority")
        for path, ref in old_refs.items():
            if path != route_path:
                if new_refs[path] != ref or before["source_content"][path] != new["source_content"][path]:
                    raise EOSValidationError("Profile repair cannot change decision or other authority", "conflicting-authority")
            elif (ref["kind"] != "handover" or
                    {k: v for k, v in ref.items() if k not in {"sha256", "revision"}} !=
                    {k: v for k, v in new_refs[path].items() if k not in {"sha256", "revision"}}):
                raise EOSValidationError("Profile repair handover identity changed", "conflicting-authority")
        allowed = {"version", "status", "date", "handover_routing"}
        a = current_metadata(before["source_content"][route_path])
        b = current_metadata(new["source_content"][route_path])
        if {k: v for k, v in a.items() if k not in allowed} != {k: v for k, v in b.items() if k not in allowed}:
            raise EOSValidationError("Profile repair handover ownership or decision metadata changed", "conflicting-authority")
        if binding["approval_ref"] not in new["authority_refs"]:
            raise EOSValidationError("Enrolled approval changed", "conflicting-authority")
        # No other payload field can be smuggled into this narrow reconciliation.
        omitted = {"route", "authority_refs", "source_content"}
        if {k: v for k, v in before.items() if k not in omitted} != {k: v for k, v in new.items() if k not in omitted}:
            raise EOSValidationError("Profile repair context differs", "conflicting-authority")
        return new

    def run(self, initiative, profile_id, *, confirm, snapshot_id, reconcile):
        work, old_context, binding, events = self._eligible(initiative, allow_paused=reconcile)
        if not confirm:
            raise EOSValidationError("Explicit existing-operator profile update confirmation required", "denied")
        prepared = [e["payload"] for e in events if e["kind"] == "provider-profile-prepared"]
        if len(prepared) != 1 or any(e["kind"] == "provider-profile-updated" for e in events):
            raise EOSValidationError("Only the single known legacy profile can be repaired once", "denied")
        old = prepared[0]
        required = {"schema_version", "profile_id", "adapter_id", "uid", "principal_binding_id", "snapshot_id",
                    "executable", "executable_sha256", "pinned_provider_version", "home", "configuration_file",
                    "configuration_file_sha256", "configuration_sha256", "credential_store"}
        if set(old) not in (required, required | {"configuration_version"}):
            raise EOSValidationError("Unknown legacy profile format", "denied")
        if (old.get("configuration_version", 1) != 1 or old["profile_id"] != profile_id or
                old["snapshot_id"] != work["snapshot_id"] or old["uid"] != binding["uid"] or
                old["principal_binding_id"] != binding["principal_binding_id"] or old["adapter_id"] != "codex"):
            raise EOSValidationError("Legacy profile binding differs", "denied")
        pending = [e["payload"] for e in events if e["kind"] == "provider-profile-update-started"]
        if pending:
            if len(pending) != 1 or not reconcile:
                raise EOSValidationError("Recorded profile update requires explicit reconciliation", "denied")
            intent = pending[0]
            if (intent["old_profile"] != old or
                    intent["binding_sha256"] != digest(binding) or
                    (snapshot_id is not None and snapshot_id != intent["new_snapshot_id"])):
                raise EOSValidationError("Recorded update was invalidated", "conflicting-authority")
            self._reconcile_generation(initiative, intent, work)
            target = intent["new_snapshot_id"]
            self._target(old_context, target, binding)
            new = self.adapter.upgrade(old, target)
            if new != intent["new_profile"]:
                raise EOSValidationError("Recorded profile target changed", "conflicting-authority")
        else:
            if reconcile:
                raise EOSValidationError("No pending profile update", "denied")
            self.adapter.validate(old, allow_legacy=True)
            target = snapshot_id or work["snapshot_id"]
            self._target(old_context, target, binding)
            new = self.adapter.upgrade(old, target)
            intent = {"repair_id": uuid.uuid4().hex, "old_snapshot_id": work["snapshot_id"],
                      "new_snapshot_id": target, "old_profile": old, "new_profile": new,
                      "binding_sha256": digest(binding), "generation": work["generation"] + 1,
                      "original_work_state": work["state"],
                      "method": "exact-prepared-native-config-v1-to-v2"}
            self.profiles._advance(initiative, work["generation"], "provider-profile-update-started", intent)
        # Both historical profiles/snapshots remain. IO is recoverable only from
        # the exact intent/backup and old/new file bytes, never a third state.
        admitted_generation = work["generation"] if pending else intent["generation"]
        fresh, again, actor, _ = self._eligible(initiative, allow_paused=reconcile)
        if fresh["generation"] != admitted_generation or actor != binding:
            raise EOSValidationError("Profile update changed before replacement", "conflicting-authority")
        self._target(again, target, actor)
        archive = self.adapter.replace_for_update(old, new, intent["repair_id"])
        with self.ledger.transaction():
            fresh, again, actor, _ = self._eligible(initiative, allow_paused=reconcile)
            if (fresh["generation"] != admitted_generation or actor != binding or
                    fresh["snapshot_id"] != intent["old_snapshot_id"]):
                raise EOSValidationError("Profile update changed concurrently", "conflicting-authority")
            self._target(again, target, actor)
            self.adapter.validate(new)
            self.ledger.event(initiative, "provider-profile-updated", new)
            self.ledger.event(initiative, "provider-profile-update-completed", {
                "repair_id": intent["repair_id"], "old_snapshot_id": intent["old_snapshot_id"],
                "new_snapshot_id": target, "old_profile_sha256": digest(old),
                "new_profile_sha256": digest(new), **archive, "verification": "unverified",
                "pause_preserved": fresh["state"] == "paused", "admitted_generation": admitted_generation})
            self.ledger.db.execute("UPDATE work SET snapshot_id=?,generation=generation+1 WHERE initiative=?",
                                   (target, initiative))
        return self.profiles.status(initiative)


    def _reconcile_generation(self, initiative, intent, work):
        if work["generation"] == intent["generation"]:
            if work["state"] != intent["original_work_state"]:
                raise EOSValidationError("Recorded work state changed without a generation", "conflicting-authority")
            return
        # Explicit recovery may finish a purely local configuration transition
        # while preserving pause. It never resumes work or adopts other changes.
        started = self.ledger.db.execute(
            "SELECT sequence FROM events WHERE initiative=? AND kind='provider-profile-update-started'",
            (initiative,)).fetchone()
        tail = list(self.ledger.db.execute(
            "SELECT kind,payload FROM events WHERE initiative=? AND sequence>? ORDER BY sequence",
            (initiative,started["sequence"])))
        pauses = [row for row in tail if row["kind"] == "pause-requested"]
        if (work["state"] != "paused" or not pauses or
                any(row["kind"] not in {"pause-requested", "snapshot"} for row in tail) or
                work["generation"] != intent["generation"] + len(pauses)):
            raise EOSValidationError("Recorded update generation changed outside pause-only recovery", "conflicting-authority")
        previous = intent["original_work_state"]
        for pause in pauses:
            if loads(pause["payload"]).get("previous_state") != previous:
                raise EOSValidationError("Recorded pause history is inconsistent", "conflicting-authority")
            previous = "paused"
