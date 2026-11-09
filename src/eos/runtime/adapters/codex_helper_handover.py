"""Exercise the account-checked handover path with an EOS-owned local helper."""
import hashlib
from io import BytesIO

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, digest
from eos.runtime.provider_account_guard import ProviderAccountGuard
from .codex import CodexAdapter
from .codex_staged_handover_fixture import CodexStagedHandoverFixture
from .codex_working_files_fixture import _WorkingFilesLease


class CodexHelperHandover(CodexStagedHandoverFixture):
    """Trusted offline composition, kept outside the shipped operator registry."""

    account_policy = "confirmed-before-and-after"

    def __init__(self, workspace, edge, *, outputs, stdout, account, snapshot_id):
        if type(workspace) is not _WorkingFilesLease or type(account) is not ProviderAccountGuard:
            raise EOSValidationError("A trusted disposable workspace and account guard are required", "denied")
        if type(outputs) is not dict or len(outputs) != 1:
            raise EOSValidationError("Helper composition requires one assigned output", "denied")
        super().__init__(workspace.plan, edge)
        self.workspace = workspace
        self.outputs = dict(outputs)
        self.stdout = stdout
        self.account = account
        self.snapshot_id = snapshot_id
        self.adapter = CodexAdapter()

    def check(self, request, context):
        if digest(request) != self.plan.request_sha256:
            raise EOSValidationError("Helper request differs from the staged input plan", "conflicting-authority")
        self.workspace.revalidate()
        return self._check_edge(request, context)

    def complete(self, request):
        before = None
        initiative = request["envelope"]["initiative_id"]
        attempt_id = request["attempt_id"]

        def before_launch():
            nonlocal before
            work = self.account.ledger.work(initiative)
            row = self.account.ledger.db.execute(
                "SELECT state,payload FROM attempts WHERE id=? AND initiative=?", (attempt_id, initiative)
            ).fetchone()
            if (work["state"] != "dispatched" or row is None or row["state"] != "dispatched" or
                    row["payload"] != canonical(request)):
                raise EOSValidationError("Helper has no current durable dispatch admission", "denied")
            before = self.account.before(initiative, attempt_id=attempt_id,
                                         snapshot_id=self.snapshot_id, generation=work["generation"])

        def after_run():
            if before is None:
                raise EOSValidationError("Missing pre-launch account check", "denied")
            work = self.account.ledger.work(initiative)
            self.account.after(initiative, before, generation=work["generation"])

        outcome = self.workspace.launch(
            self.outputs, stdout=self.stdout, revalidate=before_launch, after_run=after_run,
            stop_requested=lambda: self.account.ledger.work(initiative)["state"] != "dispatched")
        if not outcome["started"] or outcome["reason"] is not None or outcome["returncode"] != 0:
            unknown = outcome["started"]
            return {
                "schema_version": 1, "attempt_id": request["attempt_id"],
                "outcome": "unknown" if unknown else "failed", "evidence": [],
                "failure": {"code": "outcome-uncertain" if unknown else "unavailable",
                            "message": "Supervised helper did not complete."},
            }, None

        with BytesIO(self.workspace.transcript()) as stream:
            events = self.adapter.normalise_events(stream, request, returncode=0)
            result = self.adapter.result_from_events(request, events)
        if result["outcome"] != "completed":
            result["evidence"] = []
            return result, None
        if len(result["evidence"]) != 1:
            raise EOSValidationError("Helper must report one bounded handover", "denied")
        account_receipt = self.account.require_after(initiative, attempt_id)
        evidence, = result["evidence"]
        raw = self.workspace.collect(evidence["path"])
        if len(raw) > self.output_limit or hashlib.sha256(raw).hexdigest() != evidence["sha256"]:
            raise EOSValidationError("Collected helper output differs from the candidate", "denied")
        try:
            text = raw.decode("utf-8")
        except UnicodeError:
            raise EOSValidationError("Collected helper output must be UTF-8", "denied") from None
        evidence["method"] = self.evidence_method
        return result, {"request_sha256": self.plan.request_sha256, "path": evidence["path"],
                        "text": text, "account_check": digest(account_receipt)}
