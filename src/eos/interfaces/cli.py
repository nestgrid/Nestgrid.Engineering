"""First operator interface. Only Runtime owns storage and provider interaction."""
import argparse
import json
import os
from pathlib import Path
import sys
from eos.core.errors import EOSValidationError
from eos.runtime.service import RuntimeService


def parser():
    result = argparse.ArgumentParser(prog="eos", description="Local EOS context and controlled continuation. Genuine dispatch remains disabled until effective controls are verified.")
    result.add_argument("--version", action="version", version="EOS local CLI 0.1.0")
    commands = result.add_subparsers(dest="command", required=True)
    for name in ("context", "start", "status", "pause", "resume", "enrol", "decision", "export", "execute",
                 "provider-prepare", "provider-prepare-initial-preview", "provider-status", "provider-observe", "provider-recognise", "provider-bind", "provider-update",
                 "provider-qualify", "provider-backup", "provider-transition-preview", "provider-transition",
                 "provider-declare-intent", "provider-confirm-intent"):
        command = commands.add_parser(name)
        command.add_argument("--root", required=True, type=Path)
        command.add_argument("--initiative", required=True)
        command.add_argument("--state-dir", type=Path, required=name == 'provider-prepare-initial-preview',
                             help="Private controller directory outside EOS inputs; default is local user state.")
        command.add_argument("--json", action="store_true")
        if name == "context":
            command.add_argument("--config", default="eos.json")
        if name == "execute":
            command.add_argument("--request", required=True, help="EOS-relative request JSON; verification claims are not accepted.")
        if name == "provider-prepare":
            command.add_argument("--codex", required=True, type=Path, help="Exact assessed Codex executable; preparation performs no account operation.")
        if name == 'provider-prepare-initial-preview':
            command.add_argument('--snapshot', required=True)
            command.add_argument('--expected-generation', required=True, type=int)
            command.add_argument('--principal-binding-id', required=True)
            command.add_argument('--include-structural-methods', action='store_true',
                                 help='Include draft structural checks for read-only preparation.')
        if name in {"provider-observe", "provider-bind", "provider-update"}:
            command.add_argument("--profile-id", required=True)
            command.add_argument("--confirm", action="store_true", help="Explicit enrolled-operator action; never enables execution.")
            command.add_argument("--reconcile", action="store_true", help="Explicitly reconcile a recorded provider operation or expected binding; never deletes native credentials.")
        if name == "provider-update":
            command.add_argument("--snapshot", help="Explicit current snapshot; only unchanged-authority owner-handover refresh is eligible.")
        if name == "provider-bind":
            command.add_argument("--observation-id", required=True)
        if name in {'provider-recognise', 'provider-declare-intent'}:
            command.add_argument('--profile-id', required=True)
            command.add_argument('--expected-generation', required=True, type=int)
            command.add_argument('--runtime-revision', required=True)
            command.add_argument('--previous-observation-id', required=True)
            command.add_argument('--previous-failure-id', help='Exact current terminal observation failure; never reconciles or replays it.')
            command.add_argument('--confirm', action='store_true', help='One private recognition observation only; never binds identity.')
        if name == 'provider-confirm-intent':
            command.add_argument('--profile-id', required=True)
            command.add_argument('--runtime-revision', required=True)
            command.add_argument('--observation-id', required=True)
            command.add_argument('--expected-generation', required=True, type=int)
            command.add_argument('--proposal-sha256', required=True)
            command.add_argument('--confirm', action='store_true', help='Later explicit exact metadata-proposal confirmation only; never enables dispatch.')
        if name in {'provider-qualify', 'provider-backup', 'provider-transition-preview'}:
            command.add_argument('--profile-id', required=True)
        if name in {'provider-qualify', 'provider-backup', 'provider-transition'}:
            command.add_argument('--confirm', action='store_true', help='Exact enrolled-operator action; native/application hold remains until separately authorised.')
        if name in {'provider-qualify', 'provider-transition-preview', 'provider-prepare-initial-preview'}:
            command.add_argument('--descriptor-id', required=True, help='Code-owned exact build descriptor; cannot confer qualification.')
        if name == 'provider-transition-preview':
            command.add_argument('--qualification-id', required=True)
            command.add_argument('--backup-file', required=True, type=Path)
        if name == 'provider-transition':
            command.add_argument('--preview-file', required=True, type=Path, help='Private controller/previews/TRANSITION_ID.json containing the exact prior preview.')
        if name == "start":
            command.add_argument("--snapshot", required=True)
        if name == "enrol":
            command.add_argument("--approval-path", required=True)
            command.add_argument("--confirm-bootstrap", action="store_true")
            command.add_argument("--decision-right", choices=["workflow-choice"], help="Explicit named local workflow-choice right; no reserved gate authority is inferred.")
        if name == "decision":
            command.add_argument("--decision-id", required=True)
            command.add_argument("--option", required=True)
            command.add_argument("--question-sha256", required=True)
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    service = None
    try:
        state = args.state_dir
        if state is None:
            from hashlib import sha256
            root_key = sha256(str(args.root.resolve()).encode()).hexdigest()[:16]
            state = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "eos" / root_key
        if args.command != 'provider-prepare-initial-preview':
            service = RuntimeService(args.root, state, existing_only=args.command in {'status', 'provider-declare-intent'})
        if args.command == 'provider-prepare-initial-preview':
            value = RuntimeService.provider_prepare_initial_preview(args.root, state, args.initiative,
                args.descriptor_id, snapshot_id=args.snapshot, generation=args.expected_generation,
                principal_binding_id=args.principal_binding_id,
                include_structural_methods=args.include_structural_methods)
        elif args.command == "context":
            value = service.context(args.config, args.initiative)
        elif args.command == "start":
            value = service.start(args.snapshot, args.initiative)
        elif args.command == "enrol":
            value = service.enrol(args.initiative, args.approval_path, confirm=args.confirm_bootstrap, decision_right=args.decision_right)
        elif args.command == "decision":
            value = service.decision(args.initiative, args.decision_id, args.option, args.question_sha256)
        elif args.command == "execute":
            from eos.core.json_records import loads
            from eos.runtime.repository import read_bytes
            value = service.execute(args.initiative, loads(read_bytes(args.root, args.request).decode("utf-8")))
        elif args.command == "provider-prepare":
            value = service.provider_prepare(args.initiative, args.codex)
        elif args.command == "provider-status":
            value = service.provider_status(args.initiative)
        elif args.command == "provider-update":
            value = service.provider_update(args.initiative, args.profile_id, confirm=args.confirm,
                snapshot_id=args.snapshot, reconcile=args.reconcile)
        elif args.command == "provider-observe":
            value = service.provider_observe(args.initiative, args.profile_id, confirm=args.confirm, reconcile=args.reconcile)
        elif args.command == 'provider-recognise':
            from eos.runtime.provider_recognition import recognise
            from .private_recognition_display import PrivateRecognitionDisplay
            with PrivateRecognitionDisplay() as display:
                value = recognise(service, args.initiative, args.profile_id,
                    expected_generation=args.expected_generation, runtime_revision=args.runtime_revision,
                    previous_observation_id=args.previous_observation_id, previous_failure_id=args.previous_failure_id,
                    display=display, confirm=args.confirm)
        elif args.command == 'provider-declare-intent':
            from eos.runtime.provider_intent_confirmation import observe_declared_intent
            from .private_intent_ui import PrivateIntentUI
            if not args.confirm:
                raise EOSValidationError('Explicit private intent observation required', 'denied')
            with PrivateIntentUI() as private:
                declaration = private.declaration()
                value = observe_declared_intent(service, args.initiative, args.profile_id,
                    declaration=declaration, expected_generation=args.expected_generation,
                    runtime_revision=args.runtime_revision, previous_observation_id=args.previous_observation_id,
                    previous_failure_id=args.previous_failure_id, display=private, confirm=True)
        elif args.command == 'provider-confirm-intent':
            from eos.runtime.provider_intent_confirmation import confirm_intent_proposal
            value = confirm_intent_proposal(service, args.initiative, args.profile_id,
                runtime_revision=args.runtime_revision, observation_id=args.observation_id,
                expected_generation=args.expected_generation, proposal_sha256=args.proposal_sha256,
                confirm=args.confirm)
        elif args.command == "provider-bind":
            value = service.provider_bind(args.initiative, args.profile_id, args.observation_id, confirm=args.confirm, reconcile=args.reconcile)
        elif args.command == 'provider-qualify':
            value = service.provider_qualify(args.initiative, args.profile_id, args.descriptor_id, confirm=args.confirm)
        elif args.command == 'provider-backup':
            value = service.provider_backup(args.initiative, args.profile_id, confirm=args.confirm)
        elif args.command == 'provider-transition-preview':
            value = service.provider_transition_preview(args.initiative, args.profile_id, args.descriptor_id,
                args.qualification_id, args.backup_file)
        elif args.command == 'provider-transition':
            value = service.provider_transition(args.initiative, args.preview_file, confirm=args.confirm)
        else:
            value = getattr(service, args.command)(args.initiative)
        if args.json:
            print(json.dumps(value, ensure_ascii=False, sort_keys=True))
        else:
            print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except (EOSValidationError, OSError, UnicodeError) as exc:
        message = str(exc)
        if args.command in {'provider-declare-intent', 'provider-confirm-intent'} and not isinstance(exc, EOSValidationError):
            message = 'Private intent operation unavailable; no automatic retry or binding'
        error = {"error": getattr(exc, "code", "unavailable"), "message": message, "genuine_dispatch_enabled": False}
        if args.command == 'provider-recognise':
            from eos.runtime.adapters.codex_account_recognition import failure_details
            diagnostic = failure_details(getattr(exc, 'recognition_diagnostic', None))
            if diagnostic is not None:
                error['recognition_diagnostic'] = diagnostic
        print(json.dumps(error), file=sys.stderr)
        return 2
    finally:
        if service:
            service.close()


def entrypoint():
    raise SystemExit(main())
