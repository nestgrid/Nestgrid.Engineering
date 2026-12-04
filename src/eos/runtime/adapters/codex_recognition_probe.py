"""Additive recognition transport; the qualified metadata implementation stays frozen.

The fixed RPC sequence mirrors CodexAccountProbe. Only the final projection differs:
minimal labels are held transiently, never returned as observation provenance.
"""
import os
import selectors
import signal
import subprocess
import time

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads, digest
from .codex_configuration import inline_arguments
from .codex_configuration_check import _validate_configuration
from .codex_account_recognition import recognition, failure_details, issue_details
from .codex_account_probe import CodexAccountProbe
from .codex_account_startup import CodexAccountStartup


class CodexRecognitionProbe(CodexAccountProbe):
    refresh_workspace_metadata = True

    def _project(self, before, sessions, after, profile_id):
        return recognition(before, sessions, after, profile_id)

    def __init__(self):
        self._recognition = None
        self.recognition_failure = None
        self.recognition_diagnostic = None

    def observe(self, profile, configuration, *, revalidate, timeout=60):
        self._recognition = None
        self.recognition_failure = None
        self.recognition_diagnostic = None
        argv = [profile["executable"], "app-server", "--strict-config", *inline_arguments(configuration), "--listen", "stdio://"]
        process = None; selector = selectors.DefaultSelector()
        buffers = {"stdout": b""}; total = 0; stderr_bytes = 0; notifications = 0
        seen = set(); values = {}; expected_id = 1
        deadline = time.monotonic() + timeout
        requests = [(2,"config/read",{"includeLayers":True}), (3,"experimentalFeature/list",{"limit":1000}),
                    (4,"account/read",{"refreshToken":False}), (5,"accountSession/list",{"refreshWorkspaceMetadata":self.refresh_workspace_metadata}),
                    (6,"account/read",{"refreshToken":False})]
        target=6
        stage="startup"; diagnostic=None
        startup = CodexAccountStartup()
        try:
            revalidate()
            process = subprocess.Popen(argv, cwd=profile["home"],
                env={"PATH":"/usr/bin:/bin", "LANG":"C", "LC_ALL":"C", "CODEX_HOME":profile["home"]},
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                shell=False, close_fds=True, start_new_session=True)
            for name, pipe in (("stdout",process.stdout),("stderr",process.stderr)):
                os.set_blocking(pipe.fileno(),False); selector.register(pipe,selectors.EVENT_READ,name)
            def send(message):
                process.stdin.write((canonical(message)+"\n").encode());process.stdin.flush()
            send({"id":1,"method":"initialize","params":{"clientInfo":{"name":"eos_local_identity","version":"0.1.0"},
                                                           "capabilities":{"experimentalApi":True}}})
            next_request = 0
            def advance():
                nonlocal next_request, expected_id, stage
                if next_request < len(requests):
                    expected_id,method,params=requests[next_request];next_request+=1
                    stage={2:"configuration",3:"configuration",4:"account",5:"sessions",6:"account"}[expected_id]
                    send({"id":expected_id,"method":method,"params":params})
            while target not in values:
                if time.monotonic() >= deadline:
                    if stage == 'sessions' and self.refresh_workspace_metadata:
                        error = EOSValidationError('Native workspace-membership refresh deadline exceeded', 'unavailable')
                        error.recognition_reason = 'membership-refresh'
                        error.recognition_diagnostic = issue_details('workspace-membership-refresh', 'deadline')
                        raise error
                    if startup is not None and startup.pending and 1 in seen:
                        diagnostic = self._refusal('startup-snapshot-unavailable', None, expected_id, startup_wait=True)
                    raise EOSValidationError("Native identity metadata deadline exceeded", "unavailable")
                ready = selector.select(timeout=0.05)
                if not ready and process.poll() is not None:
                    raise EOSValidationError("Native identity transport closed early", "unavailable")
                for key,_ in ready:
                    data=os.read(key.fileobj.fileno(),65536)
                    if not data:
                        selector.unregister(key.fileobj)
                        if key.data=="stdout": raise EOSValidationError("Native identity transport closed early", "unavailable")
                        continue
                    total += len(data)
                    if total > 4_194_304: raise EOSValidationError("Native metadata exceeds byte limit", "protocol-error")
                    if key.data=="stderr":
                        stderr_bytes+=len(data);continue  # No raw diagnostic retention.
                    buffers["stdout"]+=data
                    if len(buffers["stdout"]) > 1_048_576: raise EOSValidationError("Native metadata line exceeds limit", "protocol-error")
                    while b"\n" in buffers["stdout"]:
                        raw,buffers["stdout"]=buffers["stdout"].split(b"\n",1)
                        item=loads(raw.decode("utf-8"))
                        if not isinstance(item,dict): raise EOSValidationError("Invalid native metadata message", "protocol-error")
                        if "method" in item:
                            startup_wait = startup is not None and startup.pending and 1 in seen
                            if "id" in item:
                                diagnostic = self._refusal("unsolicited-request", item.get("method"), expected_id, startup_wait=startup_wait)
                                raise EOSValidationError("Unsolicited native request refused", "denied")
                            method=item.get("method")
                            if not isinstance(method,str): raise EOSValidationError("Invalid native notification", "protocol-error")
                            if method == 'account/updated' and startup_wait:
                                diagnostic = self._refusal('startup-snapshot-invalid', method, expected_id, startup_wait=True)
                                if ('result' in item or 'error' in item or
                                        ('jsonrpc' in item and item['jsonrpc'] != '2.0')):
                                    raise EOSValidationError('Native startup account snapshot refused', 'denied')
                                startup.accept(item.get('params'))
                                diagnostic = None
                                notifications += 1
                                if notifications > 100: raise EOSValidationError("Native notification limit exceeded", "protocol-error")
                                advance()  # First config request follows validated readiness.
                                continue
                            if method.startswith(("account", "auth", "gatewayOAuth")) or "oauthLogin" in method:
                                diagnostic = self._refusal("auth-notification-refused", method, expected_id, startup_wait=startup_wait)
                                raise EOSValidationError("Authentication-related notification refused", "denied")
                            notifications+=1
                            if notifications > 100: raise EOSValidationError("Native notification limit exceeded", "protocol-error")
                            continue  # Discard unnecessary notification bodies, including PII.
                        ident=item.get("id")
                        if self.refresh_workspace_metadata and type(ident) is int and ident == expected_id == 5 and 'error' in item and 'result' not in item:
                            error = item['error']
                            message = error.get('message') if type(error) is dict else None
                            reasons = {'Workspace metadata request timed out': 'membership-lookup-timeout',
                                       'Failed to fetch workspace metadata': 'membership-lookup-failed',
                                       'Authentication changed while listing account sessions': 'selected-context-changed'}
                            reason = reasons.get(message, 'provider-rejected-refresh') if type(message) is str else 'provider-rejected-refresh'
                            error = EOSValidationError('Native workspace-membership refresh failed', 'unavailable')
                            error.recognition_reason = 'membership-refresh'
                            error.recognition_diagnostic = issue_details('workspace-membership-refresh', reason)
                            raise error
                        if type(ident) is not int or ident != expected_id or ident in seen or "error" in item or not isinstance(item.get("result"),dict):
                            raise EOSValidationError("Native metadata response unavailable or mismatched", "protocol-error")
                        seen.add(ident);values[ident]=item["result"]
                        if ident==1:
                            send({"method":"initialized"})
                            if startup is not None:
                                continue  # No further RPC until the one startup snapshot.
                        if ident==3:
                            # Raw CLI layer/settings must be closed before account metadata.
                            # No separate requirements-read claim is made by this transport.
                            metadata_bindings=_validate_configuration({2:values[3],3:values[2]}, None, configuration)
                        if ident == 4 and startup is not None:
                            diagnostic = self._refusal('startup-snapshot-mismatch', 'account/updated', expected_id)
                            startup.validate_account(values[4])
                            diagnostic = None
                        advance()
            if buffers["stdout"].strip(): raise EOSValidationError("Trailing native metadata is ambiguous", "protocol-error")
            stage="shutdown";process.stdin.close()
            # Drain to EOF and reject late responses/auth changes instead of losing a race.
            while selector.get_map():
                if time.monotonic() >= deadline: raise EOSValidationError("Native identity shutdown incomplete", "unavailable")
                for key,_ in selector.select(timeout=0.05):
                    data=os.read(key.fileobj.fileno(),65536)
                    if not data: selector.unregister(key.fileobj);continue
                    total+=len(data)
                    if total > 4_194_304: raise EOSValidationError("Native metadata exceeds byte limit", "protocol-error")
                    if key.data=="stderr": stderr_bytes+=len(data)
                    elif data.strip(): raise EOSValidationError("Late native metadata refused", "protocol-error")
            process.wait(timeout=max(.01,deadline-time.monotonic()))
            if process.returncode != 0: raise EOSValidationError("Native identity process did not complete", "unavailable")
            stage="revalidation";revalidate()
            stage="identity"
            identity, labels = self._project(values[4],values[5],values[6],profile["profile_id"])
            self._recognition = (identity, labels)
            return {"identity":identity, "method":"native-metadata-only", "argv_sha256":digest(argv),
                    "configuration_sha256":digest(configuration), "native_exit_code":0,
                    **metadata_bindings,
                    "message_count":len(seen), "discarded_notifications":notifications, "discarded_stderr_bytes":stderr_bytes}
        except EOSValidationError as exc:
            reason = getattr(exc, 'recognition_reason', None)
            if reason is None and stage == 'sessions' and self.refresh_workspace_metadata:
                reason = 'membership-refresh'
                cause = ('auth-notification-refused' if diagnostic is not None and
                         diagnostic.get('reason') == 'auth-notification-refused' else 'transport-or-protocol-error')
                exc.recognition_diagnostic = issue_details('workspace-membership-refresh', cause)
            if reason in {'unsafe-label', 'conflicting-labels', 'insufficient-labels', 'membership-refresh', 'identity-references'}:
                self.recognition_failure = reason
                self.recognition_diagnostic = failure_details(getattr(exc, 'recognition_diagnostic', None))
            exc.metadata_stage=stage
            if diagnostic is None and startup is not None and startup.pending and 1 in seen:
                diagnostic = self._refusal('startup-snapshot-unavailable', None, expected_id, startup_wait=True)
            if diagnostic is not None:
                exc.metadata_diagnostic=diagnostic
            raise
        except (OSError, ValueError, UnicodeError, subprocess.SubprocessError, KeyError, TypeError) as exc:
            error=EOSValidationError("Native identity metadata unavailable", "unavailable")
            error.metadata_stage=stage
            if stage == 'sessions' and self.refresh_workspace_metadata:
                self.recognition_failure = 'membership-refresh'
                self.recognition_diagnostic = issue_details('workspace-membership-refresh', 'transport-or-protocol-error')
            raise error from exc
        finally:
            selector.close()
            if process:
                if process.poll() is None:
                    try: os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=1)
                    except (ProcessLookupError,subprocess.TimeoutExpired):
                        try: os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=1)
                        except (ProcessLookupError,subprocess.TimeoutExpired): pass
                for pipe in (process.stdin,process.stdout,process.stderr):
                    if pipe and not pipe.closed: pipe.close()

    def take_recognition(self, identity):
        value, self._recognition = self._recognition, None
        if value is None or canonical(value[0]) != canonical(identity):
            raise EOSValidationError('Recognition is unavailable for this observation', 'unavailable')
        return value[1]

    def discard_recognition(self):
        self._recognition = None
