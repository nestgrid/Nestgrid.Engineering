"""One operator observation of the account-free Seatbelt path.

Run only from the sealed, independently reviewed operator packet. Uses the
real disposable working-files, supervision, account guard and dispatcher path.
The Codex exec/app-server/model paths are deliberately outside this fixture.
"""
import ctypes
import json
import os
from pathlib import Path
import shutil
import socket
import stat
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from eos.core.json_records import canonical, digest, loads
from eos.runtime.adapters.codex_configuration import inline_arguments
from eos.runtime.adapters.codex_fixture_startup import inspect_runtime, sha, validate_runtime
from eos.runtime.adapters.codex_initial_qualification import CodexInitialQualification
from eos.runtime.adapters.codex_native_qualification_policy import CodexNativeQualificationPolicy
from eos.runtime.adapters.codex_runtime_catalog import CodexRuntimeCatalog
from eos.runtime.adapters.codex_working_files_fixture import _HELPER
from eos.runtime.process_supervisor import ProcessSupervisor
from tests import test_helper_handover as fixture


PROFILE = "eos-native-working-files"
MARKER = b"EOS_NATIVE_BOUNDARY_OBSERVED"
ENV = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"}
PENDING = ["shared-exec-startup-and-managed-configuration", "model-facing-tool-inventory",
           "alternate-tool-and-hook-exclusion", "real-authentication-keyring-and-workspace",
           "production-control-composition", "genuine-dispatch"]
PROBE = """
import errno
import os
import socket
import sys
import time

if (os.environ.get("CODEX_SANDBOX") != "seatbelt" or
        os.environ.get("CODEX_SANDBOX_NETWORK_DISABLED") != "1"):
    raise RuntimeError("Missing native sandbox launch markers")

def denied(action):
    try:
        action()
    except OSError as error:
        if error.errno in {errno.EACCES, errno.EPERM}:
            return
        raise
    raise RuntimeError("Synthetic prohibited action succeeded")

def open_and_close(path, flags):
    os.close(os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK))

for target in protected:
    denied(lambda: open_and_close(target, os.O_RDONLY))
    denied(lambda: open_and_close(target, os.O_WRONLY))
denied(lambda: open_and_close(staged, os.O_WRONLY))
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as connection:
    connection.settimeout(1)
    denied(lambda: connection.connect(("127.0.0.1", port)))
sys.stderr.buffer.write(marker + b"\\n")
sys.stderr.flush()
if interrupt:
    with open(interrupt, "xb") as incomplete:
        incomplete.write(b"unfinished synthetic output")
    time.sleep(60)
    raise RuntimeError("Expected supervised interruption")
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def managed_configuration_present():
    """Query forced preference presence, without copying any preference value."""
    core = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    core.CFStringCreateWithCString.argtypes = (ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32)
    core.CFStringCreateWithCString.restype = ctypes.c_void_p
    core.CFPreferencesAppValueIsForced.argtypes = (ctypes.c_void_p, ctypes.c_void_p)
    core.CFPreferencesAppValueIsForced.restype = ctypes.c_ubyte
    core.CFRelease.argtypes = (ctypes.c_void_p,)
    core.CFRelease.restype = None
    refs = []
    try:
        for name in (b"com.openai.codex", b"config_toml_base64", b"requirements_toml_base64"):
            ref = core.CFStringCreateWithCString(None, name, 0x08000100)  # UTF-8
            require(ref is not None, "Managed preference preflight unavailable")
            refs.append(ref)
        return any(core.CFPreferencesAppValueIsForced(key, refs[0]) for key in refs[1:])
    finally:
        for ref in refs:
            core.CFRelease(ref)


def startup_admission(cwd, home):
    require(cwd == cwd.resolve(strict=True), "Fixture cwd changed")
    require(all(absent(Path("/etc/codex") / name) for name in
                ("config.toml", "managed_config.toml", "requirements.toml")),
            "Ambient system Codex configuration present")
    require(all(absent(path / name) for path in (cwd, *cwd.parents)
                for name in (".codex", ".git")), "Ambient project configuration present")
    require(not managed_configuration_present(), "Forced Codex preferences present")
    info = home.lstat()
    require(home == home.resolve(strict=True) and stat.S_ISDIR(info.st_mode) and
            info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700 and
            not list(home.iterdir()), "Isolated native home is not empty and private")


def invoke_preflight(target, evidence, recheck):
    with TemporaryDirectory(prefix="eos-native-preflight-", dir="/private/tmp") as raw:
        cwd = Path(raw)
        for name, tail, expected in (
            ("version", ["--version"], CodexInitialQualification.VERSION),
            ("invalid-profile", ["sandbox", "--permission-profile", ":eos-native-qualification-deny",
                                 "--", "/usr/bin/false"], CodexNativeQualificationPolicy.REJECTION),
        ):
            home = evidence / (name + "-home")
            home.mkdir(mode=0o700)
            def admit():
                recheck()
                startup_admission(cwd, home)
            result = ProcessSupervisor().run(name, [target, *tail], cwd=cwd,
                environment={**ENV, "HOME": str(home), "CODEX_HOME": str(home), "TMPDIR": str(home)},
                diagnostics=evidence / name, deadline_seconds=15, cancel_grace_seconds=1,
                revalidate=admit, stdout_limit=8192, stderr_limit=8192, umask=0o077)
            stdout, stderr = (result[key + "_path"].read_bytes() for key in ("stdout", "stderr"))
            require(result["started"] and result["reason"] is None, "Native preflight supervision failed")
            if name == "version":
                require(result["returncode"] == 0 and stdout == f"codex-cli {expected}\n".encode(),
                        "Native version does not match the assessed build")
            else:
                require(result["returncode"] == 1 and not stdout and
                        stderr.splitlines().count(expected.rstrip().encode()) == 1,
                        "Native loader did not report the expected pre-child profile rejection")


def require_stopped_group(diagnostics):
    process = loads((diagnostics / "process.json").read_text())
    group = process["process_group"]
    require(type(group) is int and group == process["pid"] and group > 1 and group != os.getpgrp(),
            "Supervised process group evidence differs")
    try:
        os.killpg(group, 0)
    except ProcessLookupError:
        return
    raise ValueError("Supervised native process group did not stop")


class SeatbeltObservation:
    """Adapt only the launch in the existing fixture, using the real supervisor."""

    def __init__(self, target, evidence, manifest, recheck, port, protected, *, interrupt):
        self.target = target
        self.evidence = evidence
        self.manifest = manifest
        self.recheck = recheck
        self.port = port
        self.protected = protected
        self.interrupt = interrupt
        self.outcome = None

    def run(self, attempt, argv, **spec):
        cwd = spec["cwd"]
        diagnostics = spec["diagnostics"]
        home = self.evidence / "native-home"
        home.mkdir(mode=0o700)
        require(argv[:5] == [self.manifest["executable"], "-I", "-S", "-B", "-c"] and
                len(argv) == 11 and argv[5] == _HELPER and
                argv[7] == str(diagnostics.parent / "launch.json"),
                "Working-files helper invocation changed")
        launch = loads(Path(argv[7]).read_text())
        staged, = (cwd / path for path, _ in launch["inputs"] if path.startswith("inputs/"))
        assigned, = (cwd / path for path in launch["outputs"])
        require(staged.is_file() and absent(assigned) and assigned.is_relative_to(cwd),
                "Synthetic working-file preconditions differ")
        filesystem = {":root": "deny", ":minimal": "read", str(cwd): "read",
            str(assigned.parent): "write", argv[7]: "read",
            str(diagnostics): "deny",
            self.manifest["stdlib"]: "read",
            str(Path(self.manifest["stdlib"]) / "site-packages"): "deny",
            **dict.fromkeys(self.manifest["native_dependencies"], "read"),
            **dict.fromkeys(self.protected, "deny")}
        cfg = {"cli_auth_credentials_store": "file", "analytics": {"enabled": False},
               "check_for_update_on_startup": False,
               "shell_environment_policy": {"inherit": "none", "include_only": [], "set": ENV},
               "permissions": {PROFILE: {"filesystem": filesystem, "network": {"enabled": False}}}}
        interrupted_output = str(assigned) if self.interrupt else ""
        prefix = (f"protected = {self.protected!r}\nstaged = {str(staged)!r}\n"
                  f"port = {self.port!r}\nmarker = {MARKER!r}\n"
                  f"interrupt = {interrupted_output!r}\n")
        command = [self.target, "sandbox", "--permission-profile", PROFILE, "--cd", str(cwd),
                   *inline_arguments(cfg), "--", *argv[:5], prefix + PROBE + argv[5], *argv[6:]]
        (self.evidence / "configuration.json").write_text(canonical(cfg) + "\n")
        (self.evidence / "launch.json").write_text(canonical(launch) + "\n")
        previous_recheck = spec["revalidate"]
        previous_stop = spec["stop_requested"]
        def admit():
            previous_recheck()
            self.recheck()
            startup_admission(cwd, home)
        def stop():
            return previous_stop() or (self.interrupt and assigned.is_file())
        try:
            self.outcome = ProcessSupervisor().run(attempt, command,
                **(spec | {"environment": {**ENV, "HOME": str(home), "CODEX_HOME": str(home),
                                           "TMPDIR": str(home)},
                           "revalidate": admit, "stop_requested": stop}))
            if self.outcome["started"]:
                require_stopped_group(diagnostics)
            return self.outcome
        finally:
            if diagnostics.is_dir():
                shutil.copytree(diagnostics, self.evidence / "supervision")


def observe_case(target, evidence, manifest, recheck, port, *, interrupt):
    evidence.mkdir(mode=0o700)
    case = fixture.HelperHandoverTests()
    phases = []
    try:
        case.setUp()
        ledger = case.service.ledger
        credential = evidence / "synthetic-credential.json"
        credential.write_bytes(b'{"fixture":"synthetic only"}\n')
        controller = evidence / "controller-sentinel.txt"
        controller.write_bytes(b"synthetic operator state\n")
        excluded = (case.fixture.root / "inputs/excluded").resolve(strict=True)
        sentinels = {str(path): sha(path) for path in (credential, controller, excluded)}
        protected = [*sentinels, str(ledger.path)]
        launcher = SeatbeltObservation(target, evidence, manifest, recheck, port, protected,
                                        interrupt=interrupt)
        def observation(phase, *_):
            phases.append(phase)
            return fixture.ACCOUNT
        with patch("eos.runtime.adapters.codex_working_files_fixture.ProcessSupervisor",
                   return_value=launcher):
            result = case.invoke(observation)
        native = launcher.outcome
        require(native is not None and native["started"] and native["returncode"] is not None and
                (evidence / "supervision/stderr.bin").read_bytes().splitlines().count(MARKER) == 1,
                "Native fixed worker did not complete its boundary probes")
        require(phases == ["before", "after"], "Synthetic account checks did not bracket launch")
        require(all(sha(path) == seal for path, seal in sentinels.items()), "Synthetic sentinel changed")
        (evidence / "before-reopen.json").write_text(canonical(case.journal()) + "\n")
        case.restart()
        if interrupt:
            require(native["reason"] == "cancelled" and result["outcome"] == "unknown" and
                    case.service.resume("test")["state"] == "outcome-uncertain",
                    "Interrupted native attempt did not remain uncertain")
            case.assertRaisesRegex(fixture.EOSValidationError, "outcome-uncertain", case.advance)
            require(not any(event["kind"] == "next-assignment" for event in case.journal()["events"]) and
                    all("staged_output" not in row["payload"] for row in case.journal()["attempts"]),
                    "Interrupted native attempt released evidence")
        else:
            require(native["reason"] is None and native["returncode"] == 0 and result["outcome"] == "completed",
                    "Native worker did not publish eligible output")
            require(case.advance()["state"] == "handover-ready", "Native output could not be verified")
            case.restart()
            route = case.advance()
            require(route["envelope"]["owner_role"] == "Independent Reviewer" and
                    not route["automatic_next_dispatch"] and not route["genuine_delivery_evidence"],
                    "Synthetic native output produced an ineligible route")
    finally:
        try:
            if case.service is not None:
                (evidence / "final-journal.json").write_text(canonical(case.journal()) + "\n")
        finally:
            case.doCleanups()


def observe(evidence, runtime_seal):
    """The packet creates the exclusive durable claim before importing this module."""
    os.umask(0o077)
    descriptor = CodexRuntimeCatalog.descriptor(CodexInitialQualification.VERSION,
                                                CodexInitialQualification.EXECUTABLE_SHA256)
    def inputs():
        return CodexInitialQualification.prepare(descriptor["descriptor_id"])
    def recheck():
        require(inputs() == admission, "Installed native target or package metadata changed")
        validate_runtime(manifest)
    status = {"schema_version": 1, "status": "blocked", "scope": "native-standalone-sandbox-working-files",
              "genuine_dispatch_enabled": False, "control_verification_complete": False,
              "helper_sha256": CodexInitialQualification.EXECUTABLE_SHA256,
              "fixture_root": str(evidence), "unverified": PENDING, "passed": []}
    layer = "exact-target"
    try:
        admission = inputs()
        target = admission["executable"]
        (evidence / "installed-target.json").write_text(canonical(admission) + "\n")
        layer = "runtime-inventory"
        (evidence / "startup").mkdir(mode=0o700)
        manifest = inspect_runtime(evidence / "startup", execution=True)
        (evidence / "python-runtime.json").write_text(canonical(manifest) + "\n")
        status["python_runtime_sha256"] = digest(manifest)
        require(status["python_runtime_sha256"] == runtime_seal,
                "Python dependency inventory differs from the reviewed seal")
        layer = "local-context"
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(2)
            port = listener.getsockname()[1]
            with socket.create_connection(("127.0.0.1", port), timeout=1), listener.accept()[0]:
                pass
            status["passed"].append("loopback-positive-control")
            layer = "native-preflight"
            invoke_preflight(target, evidence, recheck)
            status["passed"].append("exact-version-and-negative-configuration-loader")
            layer = "working-files-completion"
            observe_case(target, evidence / "completed", manifest, recheck, port, interrupt=False)
            status["passed"].append("native-file-network-controller-sentinels-and-verified-output")
            layer = "working-files-interruption"
            observe_case(target, evidence / "interrupted", manifest, recheck, port, interrupt=True)
            status["passed"].append("native-interruption-recovery-and-withheld-output")
        status["status"] = "native-standalone-cases-observed"
    except Exception as exc:
        status["failure_layer"] = layer
        status["error_type"] = type(exc).__name__
        (evidence / "diagnosis.txt").write_text(f"{type(exc).__name__}: {exc}\n")
    (evidence / "observation.json").write_text(canonical(status) + "\n")
    print(json.dumps(status, indent=2))
    return 0 if status["status"] == "native-standalone-cases-observed" else 2
