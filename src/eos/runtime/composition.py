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


def compose_staged_handover_fixture(service, initiative, workspace, *, snapshot_id, generation):
    """Prepare the closed fixture through the current enrolled assignment."""
    from .adapters.codex_staged_handover_fixture import CodexStagedHandoverFixture
    from .adapters.codex_worker_staging import prepare_worker_inputs

    request = service.prepare_request(initiative, snapshot_id=snapshot_id, generation=generation)
    context = service._snapshot(snapshot_id)
    edge, = (edge for edge in context["configuration"]["edges"]
             if edge["edge_id"] == request["envelope"]["edge_id"])
    plan = prepare_worker_inputs(request, source=service.root, workspace=workspace,
                                 controller=service.ledger.directory)
    fixture = CodexStagedHandoverFixture(plan, edge)
    service.control_check = fixture.check
    return fixture


def compose_helper_handover(service, initiative, workspace, *, outputs, stdout, account, snapshot_id, generation):
    """Connect the disposable helper and simulated account evidence to the dispatcher."""
    from .adapters.codex_helper_handover import CodexHelperHandover

    request = service.prepare_request(initiative, snapshot_id=snapshot_id, generation=generation)
    context = service._snapshot(snapshot_id)
    edge, = (edge for edge in context["configuration"]["edges"]
             if edge["edge_id"] == request["envelope"]["edge_id"])
    fixture = CodexHelperHandover(workspace, edge, outputs=outputs, stdout=stdout, account=account,
                                  snapshot_id=snapshot_id)
    if (account.ledger is not service.ledger or account.revalidate != service._snapshot or
            fixture.plan.source != service.root or
            fixture.plan.controller != service.ledger.directory):
        raise EOSValidationError("Helper workspace is outside this controller", "denied")
    fixture.check(request, context)
    service.control_check = fixture.check
    return fixture


def identity_provider(adapter_id, controller):
    if adapter_id != "codex":
        raise EOSValidationError("Identity adapter is unsupported", "unsupported-capability")
    from .adapters.codex_provider_profile import CodexProviderProfile
    return CodexProviderProfile(controller)
