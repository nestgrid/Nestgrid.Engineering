"""Compose Codex translation and shared supervision for code-owned synthetic work."""
from eos.core.errors import EOSValidationError
from eos.runtime.process_supervisor import ProcessSupervisor
from .codex_synthetic_binding import CodexSyntheticBinding


class CodexExecution:
    """A scoped test composition; absence of production verification stays closed."""

    execution_scope = "synthetic-conformance"

    def __init__(self, binding, *, supervisor=None, stop_requested=None, admitted=None):
        if type(binding) is not CodexSyntheticBinding:
            raise EOSValidationError("A trusted code-owned synthetic binding is required", "denied")
        self.binding = binding
        self.supervisor = supervisor or ProcessSupervisor()
        self.stop_requested = stop_requested
        self.admitted = admitted
        self._events = {}

    def check(self, request, context):
        if self.supervisor.is_cancelled(request["attempt_id"]):
            raise EOSValidationError("Attempt has a cancellation intent", "cancelled")
        return self.binding.check(request, context)

    def invoke(self, request, adapter):
        binding = self.binding
        self._admitted(request)
        binding.revalidate(request)
        if adapter._executable != str(binding.executable) or adapter._schema_files.get(request["output_schema_id"]) != binding.schema_file:
            raise EOSValidationError("Adapter differs from bound synthetic invocation", "denied")
        argv = adapter.build_argv(request, binding.policy_file)
        environment = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C", "CODEX_HOME": str(binding.home)}
        result = self.supervisor.run(request["attempt_id"], argv, cwd=binding.root, environment=environment,
            diagnostics=binding.diagnostics, deadline_seconds=request["grant"]["deadline_seconds"],
            cancel_grace_seconds=request["grant"]["cancel_grace_seconds"],
            revalidate=lambda: self._consume(request), stop_requested=self.stop_requested)
        try:
            binding.verify_inputs()
        except (EOSValidationError, OSError):
            result["reason"] = result["reason"] or "input-changed"
        events = []
        if result["stdout_path"].is_file():
            with result["stdout_path"].open("rb") as stream:
                events = list(adapter.normalise_events(stream, request, returncode=result["returncode"]))
        if result["reason"] is not None:
            # Truncation/timeout/cancellation never becomes completion, even if a
            # provider emitted a success record before losing supervision.
            outcome = "unknown" if result["started"] else "failed"
            terminal = {"schema_version": 1, "attempt_id": request["attempt_id"], "outcome": outcome,
                        "evidence": [], "failure": {"code": "outcome-uncertain" if result["started"] else "unavailable",
                                                    "message": "Supervised synthetic invocation did not complete."}}
            partial = [event for event in events if event["kind"] not in {"completed", "failed", "cancelled"}]
            session = next((event["session_ref"] for event in partial if event["session_ref"] is not None), None)
            events = partial + [{"schema_version": 1, "work_id": request["envelope"]["work_id"],
                       "attempt_id": request["attempt_id"], "adapter_id": "codex", "session_ref": session,
                       "kind": "failed", "payload": {"result": terminal}}]
        else:
            terminal = adapter.result_from_events(request, events)
        self._events[request["attempt_id"]] = events
        return terminal

    def _admitted(self, request):
        if self.admitted is None or self.admitted(request) is not True:
            raise EOSValidationError("Invocation has no current durable dispatch admission", "denied")

    def _consume(self, request):
        self._admitted(request)
        self.binding.consume(request)

    def events(self, attempt_id):
        return tuple(self._events.get(attempt_id, ()))

    def cancel(self, attempt_id):
        return self.supervisor.cancel(attempt_id)
