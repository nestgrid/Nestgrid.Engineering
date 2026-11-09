"""Codex translation and a trusted, scoped execution port for EOS contract v1.

Default composition launches nothing. Synthetic composition can use the shared
supervisor; it establishes no production capability. Runtime owns authority,
receipts, output verification and routing.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from copy import deepcopy
import hashlib
import math
import os
from pathlib import Path, PurePosixPath
import signal
import subprocess
import tomllib
import uuid

from eos.core.contracts import validate_record
from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads
from .codex_configuration import inline_arguments
from .codex_policy import PINNED_PROVIDER_VERSION


_MAX_LINE_BYTES = 1_048_576
_MAX_CANCEL_GRACE = 30
_FAILURES = {
    "permission_denied": "denied",
    "denied": "denied",
    "authentication_error": "auth",
    "unauthorized": "auth",
    "quota_exceeded": "quota",
    "rate_limit_exceeded": "quota",
    "unavailable": "unavailable",
    "deadline_exceeded": "deadline",
    "cancelled": "cancelled",
}


def _failure(code: str) -> dict:
    # Provider error messages can contain credentials, commands or file contents.
    return {"code": code, "message": f"Codex adapter: {code}."}


def _json_object(text: str) -> dict:
    value = loads(text)
    if not isinstance(value, dict):
        raise ValueError("Expected an object")
    # JSON escape syntax can conceal lone surrogates; large exponents can
    # overflow to infinity without using a JSON 'Infinity' constant.
    canonical(value).encode("utf-8", errors="strict")
    return value


def _session(value: object) -> str:
    # Names can select a different thread; only a captured exact UUID is usable.
    if not isinstance(value, str):
        raise ValueError("Invalid session")
    if str(uuid.UUID(value)) != value:
        raise ValueError("Non-canonical session")
    return value


def _candidate_result(value: dict, request: dict) -> dict:
    validate_record("Result", value)
    if value["attempt_id"] != request["attempt_id"]:
        raise ValueError("Mismatched result attempt")
    result = deepcopy(value)
    for evidence in result["evidence"]:
        # Do not interpret model claims of passing checks as verification.
        evidence["verification"] = "candidate"
        evidence["method"] = "provider-assertion"
        if evidence["attempt_id"] != request["attempt_id"]:
            raise ValueError("Mismatched evidence attempt")
        if evidence["producer_id"] != request["envelope"]["performer_id"]:
            raise ValueError("Mismatched evidence producer")
        if evidence["input_refs"] != request["input_refs"]:
            raise ValueError("Mismatched evidence inputs")
        path = evidence["path"]
        parts = PurePosixPath(path).parts
        if (
            not path or path == "." or path.startswith("/") or "\\" in path or ":" in path
            or ".." in parts or path != str(PurePosixPath(path))
            or any(ord(char) < 32 or ord(char) == 127 for char in path)
        ):
            raise ValueError("Unsafe evidence path")
    # Retain only a normalised failure, never model/provider diagnostic text.
    if "failure" in result:
        code = result["failure"].get("code")
        allowed = {
            "invalid-config", "unsupported-capability", "denied", "unavailable",
            "auth", "quota", "deadline", "cancelled", "provider-failed",
            "protocol-error", "outcome-uncertain",
        }
        result["failure"] = _failure(code if code in allowed else "provider-failed")
    validate_record("Result", result)
    return result


class CodexAdapter:
    """Translate requests and recorded JSONL; genuine dispatch stays disabled.

    ``schema_files`` is a trusted Runtime mapping from neutral schema IDs to
    controller-owned JSON schema files. ``policy_file`` must be the generated
    ``eos-worker.config.toml``. Its complete non-secret settings become explicit
    CLI overrides: --ignore-user-config suppresses named profile files as well.
    Any future launcher must bind the clean home, executable/version, workspace,
    policy and effective controls independently; argv supplies no such proof.
    """

    adapter_id = "codex"
    pinned_provider_version = PINNED_PROVIDER_VERSION

    def __init__(
        self, *, executable: str = "codex", schema_files: Mapping[str, str | Path] | None = None,
        execution=None
    ) -> None:
        if not isinstance(executable, str) or not executable or "\x00" in executable:
            raise EOSValidationError("Invalid trusted Codex executable")
        self._executable = executable
        self._schema_files = dict(schema_files or {})
        if execution is not None:
            from .codex_execution import CodexExecution
            if type(execution) is not CodexExecution:
                raise EOSValidationError("Invalid trusted execution composition", "denied")
        self._execution = execution
        # Legacy offline cancellation registry. A scoped executor owns supervision.
        self._processes: dict[str, tuple[object, int, float]] = {}
        self._cancelled_attempts: set[str] = set()

    def describe(self) -> dict:
        """Return documented support only; no installed control is verified."""
        states = {
            "invocation": "documented", "events": "documented",
            "exact-session-continuation": "documented", "cancellation": "documented",
            "resource-controls": "unsupported", "tool-controls": "unsupported",
            "network-controls": "unsupported", "controller-isolation": "unsupported",
        }
        return {
            "adapter_id": self.adapter_id, "adapter_version": "0.1",
            "provider_version": None, "pinned_provider_version": self.pinned_provider_version,
            "contract_versions": [1], "live_dispatch": False,
            "capabilities": {
                name: {"status": state, "evidence_ref": None, "effective_config_sha256": None}
                for name, state in states.items()
            },
        }

    def _request(self, request: dict) -> None:
        validate_record("Request", request)
        if request["adapter_id"] != self.adapter_id:
            raise EOSValidationError("Request belongs to another adapter")
        if "\x00" in request["objective"]:
            raise EOSValidationError("Objective contains a NUL character")
        continuation = request.get("continuation")
        if continuation is not None:
            self._continuation(continuation)

    def _continuation(self, handle: object) -> str:
        try:
            if not isinstance(handle, dict) or set(handle) != {"adapter_id", "session_id"}:
                raise ValueError("Invalid continuation handle")
            if handle["adapter_id"] != self.adapter_id:
                raise ValueError("Wrong continuation adapter")
            return _session(handle["session_id"])
        except (ValueError, TypeError, AttributeError) as exc:
            raise EOSValidationError("An exact captured Codex session is required") from exc

    @staticmethod
    def _trusted_file(value: str | Path) -> Path:
        try:
            path = Path(value)
            if not path.is_absolute() or path != path.resolve(strict=True) or not path.is_file():
                raise ValueError("Expected a canonical existing absolute file")
            return path
        except (ValueError, TypeError, OSError, RuntimeError) as exc:
            raise EOSValidationError("Invalid trusted adapter file") from exc

    def worker_configuration(self, request, *, source, workspace, controller):
        """Plan the production worker profile without starting a process."""
        from .codex_worker_configuration import worker_configuration
        self._request(request)
        return worker_configuration(request, source=source, workspace=workspace, controller=controller)

    def build_argv(self, request: dict, policy_file: str | Path) -> list[str]:
        """Build fixed arguments only; never accept flags from a request.

        The schema ID is resolved by Runtime configuration, never used as a path.
        Authentication is separate from this generated, non-secret configuration.
        """
        self._request(request)
        if request["attempt_id"] in self._cancelled_attempts:
            raise EOSValidationError("Attempt has a cancellation intent", code="cancelled")
        policy = self._trusted_file(policy_file)
        if policy.name != "eos-worker.config.toml":
            raise EOSValidationError("The generated eos-worker profile is required")
        schema = self._schema_files.get(request["output_schema_id"])
        if schema is None:
            raise EOSValidationError("Output schema ID has no trusted file binding")
        schema = self._trusted_file(schema)
        try:
            configuration = tomllib.loads(policy.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
            raise EOSValidationError("Generated Codex configuration is invalid") from exc
        permissions = configuration.get("permissions")
        if (configuration.get("default_permissions") != "eos-worker" or not isinstance(permissions, dict) or
                not isinstance(permissions.get("eos-worker"), dict) or
                not isinstance(configuration.get("model_provider"), str) or not configuration["model_provider"]):
            raise EOSValidationError("Explicit provider and generated eos-worker permissions are required")
        argv = [
            self._executable, "exec", "--ignore-user-config", "--strict-config",
            *inline_arguments(configuration), "--json", "--color", "never",
            "--output-schema", str(schema),
        ]
        if self._execution is not None:
            # Clean EOS-owned fixtures have no Git metadata and retain no session.
            # These fixed flags are not supplied by request/configuration data.
            argv += ["--ephemeral", "--skip-git-repo-check"]
        continuation = request.get("continuation")
        if continuation is not None:
            argv += ["resume", "--", self._continuation(continuation), request["objective"]]
        else:
            argv += ["--", request["objective"]]
        return argv

    @property
    def execution_scope(self):
        return self._execution.execution_scope if self._execution else "unverified"

    def invoke(self, request: dict, *, control_evidence: object = None) -> dict:
        """Refuse dispatch, including self-asserted/stale/version-mismatched proof.

        A dictionary saying 'verified' cannot establish independent verification.
        A code-owned synthetic binding is the only currently supported executor.
        Caller-supplied proof never enables it or genuine provider execution.
        """
        self._request(request)
        if request["attempt_id"] in self._cancelled_attempts:
            raise EOSValidationError("Attempt has a cancellation intent", code="cancelled")
        if control_evidence is not None:
            raise EOSValidationError("Caller control evidence cannot enable dispatch", "unsupported-capability")
        if self._execution is not None:
            return self._execution.invoke(request, self)
        raise EOSValidationError(
            "Genuine Codex dispatch is disabled: independently verified complete "
            "version/configuration-bound controls and a trusted launcher are unavailable",
            code="unsupported-capability",
        )

    def events(self, handle):
        if (not isinstance(handle, dict) or handle.get("adapter_id") != self.adapter_id or
                not isinstance(handle.get("attempt_id"), str)):
            raise EOSValidationError("Invalid event handle")
        return self._execution.events(handle["attempt_id"]) if self._execution else ()

    def normalise_events(
        self, lines: Iterable[str | bytes], request: dict, *, returncode: int | None = 0
    ) -> Iterator[dict]:
        """Yield ordered, sanitised contract events from complete JSONL records.

        Each input element is one record (the final newline is optional). Runtime
        supplies receipt time/sequence and deduplication. Terminal events are held
        until EOF so trailing corruption cannot publish completion. Only a valid
        neutral Result in the final agent message can assert completion; that
        assertion still requires independent Runtime verification.
        """
        self._request(request)
        if isinstance(lines, (str, bytes)):
            raise EOSValidationError("Expected an iterable of JSONL records")
        if returncode is not None and type(returncode) is not int:
            raise EOSValidationError("Invalid process exit status")
        session_id = None
        expected_session = request.get("continuation")
        if expected_session is not None:
            expected_session = self._continuation(expected_session)
        terminal = None
        final_message = None
        denied = False

        def event(kind: str, payload: dict) -> dict:
            return {
                "schema_version": 1, "work_id": request["envelope"]["work_id"],
                "attempt_id": request["attempt_id"], "adapter_id": self.adapter_id,
                "session_ref": (
                    {"adapter_id": self.adapter_id, "session_id": session_id}
                    if session_id else None
                ),
                "kind": kind, "payload": payload,
            }

        def uncertain(reason: str) -> dict:
            return event("failed", {
                "failure": _failure("outcome-uncertain"), "cause": reason,
                "result": {
                    "schema_version": 1, "attempt_id": request["attempt_id"],
                    "outcome": "unknown", "evidence": [],
                    "failure": _failure("outcome-uncertain"),
                },
            })

        try:
            for line in lines:
                if isinstance(line, bytes):
                    if len(line) > _MAX_LINE_BYTES:
                        raise ValueError("Oversized event")
                    line = line.decode("utf-8", errors="strict")
                if not isinstance(line, str) or len(line.encode("utf-8")) > _MAX_LINE_BYTES:
                    raise ValueError("Invalid event record")
                record = _json_object(line)
                kind = record.get("type")
                if not isinstance(kind, str) or not kind:
                    raise ValueError("Missing event type")
                if "attempt_id" in record and record["attempt_id"] != request["attempt_id"]:
                    raise ValueError("Mismatched event attempt")
                if terminal is not None:
                    raise ValueError("Event after terminal record")
                if kind == "thread.started":
                    if session_id is not None:
                        raise ValueError("Repeated session start")
                    captured_session = _session(record.get("thread_id"))
                    if expected_session is not None and captured_session != expected_session:
                        raise ValueError("Mismatched continued session")
                    session_id = captured_session
                    yield event("started", {})
                    continue
                if "thread_id" in record and record["thread_id"] != session_id:
                    raise ValueError("Mismatched session")
                if kind in {"turn.failed", "error"}:
                    error = record.get("error")
                    if error is not None and not isinstance(error, dict):
                        raise ValueError("Invalid failure")
                    terminal = _FAILURES.get((error or {}).get("code"), "provider-failed")
                    continue
                if session_id is None:
                    raise ValueError("Event before session start")
                if kind == "turn.started":
                    yield event("progress", {"stage": "turn-started"})
                elif kind in {"item.started", "item.updated", "item.completed"}:
                    item = record.get("item")
                    if not isinstance(item, dict) or not isinstance(item.get("type"), str):
                        raise ValueError("Invalid item")
                    item_kind = item["type"]
                    tools = {
                        "command_execution": "command", "file_change": "file",
                        "mcp_tool_call": "external-tool", "web_search": "web",
                    }
                    if item_kind in tools:
                        error = item.get("error")
                        if isinstance(error, dict) and error.get("code") in {"denied", "permission_denied"}:
                            denied = True
                            yield event("permission-denied", {"failure": _failure("denied")})
                        else:
                            yield event("action-attempted", {"tool": tools[item_kind]})
                    elif item_kind == "agent_message" and kind == "item.completed":
                        if not isinstance(item.get("text"), str):
                            raise ValueError("Missing final text")
                        final_message = item["text"]
                        yield event("progress", {"stage": "message-received"})
                    else:
                        # Opaque diagnostic fingerprint, no provider text or identifiers.
                        digest = hashlib.sha256(line.encode("utf-8")).hexdigest()
                        yield event("progress", {"diagnostic": {"sha256": digest}})
                elif kind == "turn.completed":
                    usage = record.get("usage")
                    if usage is not None:
                        if not isinstance(usage, dict):
                            raise ValueError("Invalid usage")
                        counts = {}
                        for name in ("input_tokens", "cached_input_tokens", "output_tokens"):
                            if name in usage:
                                if type(usage[name]) is not int or usage[name] < 0:
                                    raise ValueError("Invalid token count")
                                counts[name] = usage[name]
                        yield event("usage", {
                            "scope": "attempt", "measurement": "provider-reported", "tokens": counts,
                        })
                    terminal = "completed"
                else:
                    digest = hashlib.sha256(line.encode("utf-8")).hexdigest()
                    yield event("progress", {"diagnostic": {"sha256": digest}})
        except (ValueError, TypeError, KeyError, UnicodeError, RecursionError, OSError):
            yield uncertain("protocol-error")
            return

        if terminal is None or returncode is None:
            yield uncertain("missing-terminal-result")
        elif terminal != "completed":
            outcome = {"denied": "denied", "cancelled": "cancelled"}.get(terminal, "failed")
            if terminal == "denied":
                yield event("permission-denied", {"failure": _failure("denied")})
            yield event("cancelled" if terminal == "cancelled" else "failed", {
                "failure": _failure(terminal),
                "result": {
                    "schema_version": 1, "attempt_id": request["attempt_id"],
                    "outcome": outcome, "evidence": [], "failure": _failure(terminal),
                },
            })
        elif returncode != 0:
            yield uncertain("provider-exit-conflict")
        else:
            try:
                if final_message is None:
                    raise ValueError("Missing structured result")
                result = _candidate_result(_json_object(final_message), request)
            except (EOSValidationError, ValueError, TypeError, KeyError, RecursionError):
                yield uncertain("protocol-error")
                return
            if denied:
                result.update(outcome="denied", failure=_failure("denied"))
            outcome = result["outcome"]
            kind = {"completed": "completed", "cancelled": "cancelled"}.get(outcome, "failed")
            if outcome == "unknown":
                result["failure"] = _failure("outcome-uncertain")
            yield event(kind, {"result": result})

    def result_from_events(self, request: dict, events: Iterable[dict]) -> dict:
        """Consume adapter events into a neutral Result; completion is a candidate."""
        self._request(request)
        terminal = None
        invalid = False
        for event in events:
            if (
                not isinstance(event, dict) or event.get("attempt_id") != request["attempt_id"]
                or event.get("adapter_id") != self.adapter_id or terminal is not None
                or event.get("work_id") != request["envelope"]["work_id"]
            ):
                invalid = True
                continue
            if event.get("kind") in {"completed", "failed", "cancelled"}:
                payload = event.get("payload")
                terminal = payload.get("result") if isinstance(payload, dict) else None
                if not isinstance(terminal, dict):
                    invalid = True
                elif event["kind"] != {
                    "completed": "completed", "cancelled": "cancelled"
                }.get(terminal.get("outcome"), "failed"):
                    invalid = True
        if terminal is not None and not invalid:
            try:
                return _candidate_result(terminal, request)
            except (EOSValidationError, ValueError, TypeError, KeyError):
                pass
        return {
            "schema_version": 1, "attempt_id": request["attempt_id"],
            "outcome": "unknown", "evidence": [], "failure": _failure("outcome-uncertain"),
        }

    def cancel(self, handle: dict) -> dict:
        """Boundedly signal a supervisor-owned process group; never claim rollback.

        Handles are adapter/attempt tagged. Unknown handles never target a PID.
        Even group disappearance cannot prove that external effects have stopped.
        A future supervisor alone may register a new-session process and its grant
        grace in ``_processes``; provider data must never populate that registry.
        """
        if (
            not isinstance(handle, dict) or handle.get("adapter_id") != self.adapter_id
            or not isinstance(handle.get("attempt_id"), str) or not handle["attempt_id"]
        ):
            raise EOSValidationError("Invalid cancellation handle")
        attempt = handle["attempt_id"]
        self._cancelled_attempts.add(attempt)
        if self._execution is not None:
            return self._execution.cancel(attempt)
        result = {
            "status": "unknown", "outcome": "unknown", "process_exited": False,
            "failure": _failure("outcome-uncertain"),
        }
        owned = self._processes.get(attempt)
        if owned is None:
            return result
        process, pgid, grace = owned
        if (
            type(pgid) is not int or pgid <= 1 or pgid == os.getpgrp()
            or process.pid != pgid or isinstance(grace, bool)
            or not isinstance(grace, (int, float)) or not math.isfinite(grace)
            or not 0 < grace <= _MAX_CANCEL_GRACE
        ):
            return result
        try:
            if process.poll() is None and os.getpgid(process.pid) != pgid:
                return result
            for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(pgid, sig)
                    result["status"] = "requested"
                except ProcessLookupError:
                    break
                try:
                    process.wait(timeout=grace)
                except subprocess.TimeoutExpired:
                    pass
                # The leader may exit before children; check the whole group.
                try:
                    os.killpg(pgid, 0)
                except ProcessLookupError:
                    break
            result["process_exited"] = process.poll() is not None
        except (OSError, subprocess.SubprocessError):
            pass
        return result
