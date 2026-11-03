"""Trusted application composition; no repository/CLI-supplied execution ports."""
from eos.core.errors import EOSValidationError
from eos.core.json_records import loads, digest
from .assigned_output_policy import AssignedOutputPolicy
from .adapters.codex import CodexAdapter
from .adapters.codex_execution import CodexExecution
from .adapters.codex_synthetic_binding import CodexSyntheticBinding


def operator_adapter(adapter_id):
    """Closed shipped registry; input data cannot supply constructors or executables."""
    if adapter_id != "codex":
        raise EOSValidationError("Execution adapter is unsupported", "unsupported-capability")
    return CodexAdapter()


def compose_synthetic_codex(service, binding):
    """Code-owned test entry point, never real capability or operator authority."""
    if (type(binding) is not CodexSyntheticBinding or binding.root != service.root or
            not binding.home.is_relative_to(service.ledger.directory) or
            not binding.diagnostics.parent.is_relative_to(service.ledger.directory)):
        raise EOSValidationError("Synthetic composition is outside this controller", "denied")
    initiative = binding.request["envelope"]["initiative_id"]
    def admitted(request):
        row = service.ledger.db.execute("SELECT state,payload FROM attempts WHERE id=? AND initiative=?",
            (request["attempt_id"], initiative)).fetchone()
        return (row is not None and row["state"] == "dispatched" and
                digest(loads(row["payload"])) == digest(request) and
                service.ledger.work(initiative)["state"] == "dispatched")
    execution = CodexExecution(binding,
        stop_requested=lambda: service.ledger.work(initiative)["state"] in {"paused", "awaiting-decision"},
        admitted=admitted)
    service.control_check = execution.check
    service.policy_check = AssignedOutputPolicy(service.root)
    return CodexAdapter(executable=str(binding.executable),
        schema_files={binding.request["output_schema_id"]: binding.schema_file}, execution=execution)


def identity_provider(adapter_id, controller):
    if adapter_id != "codex":
        raise EOSValidationError("Identity adapter is unsupported", "unsupported-capability")
    from .adapters.codex_provider_profile import CodexProviderProfile
    return CodexProviderProfile(controller)
