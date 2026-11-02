"""Bounded read-only startup inventory for the macOS CPython fixture, not isolation."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import sysconfig

from eos.core.errors import EOSValidationError
from eos.core.json_records import loads

ENVIRONMENT = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "C", "LC_ALL": "C"}
PYTHON_FLAGS = ["-I", "-S", "-B"]
_AUDIT = '''import sys, json, pathlib
print(json.dumps({"executable": sys.executable, "prefix": sys.prefix,
"base_prefix": sys.base_prefix, "version": sys.version,
"isolated": sys.flags.isolated, "no_site": sys.flags.no_site,
"no_bytecode": sys.flags.dont_write_bytecode, "path": sys.path,
"files": sorted({p for m in sys.modules.values() for p in
(getattr(m, "__file__", None), getattr(m, "__cached__", None))
if p and not p.startswith("<")})}))'''
_EXECUTION_AUDIT = _AUDIT.replace("import sys, json, pathlib", """import sys, json, pathlib
import argparse, contextlib, datetime, hashlib, os, re, socket, sqlite3, stat
import subprocess, time, uuid, zipfile, zipimport, runpy""")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _unsupported(message):
    raise EOSValidationError(message, "unsupported-capability")


def _inspect_run(argv, evidence_dir=None):
    """Retain private inspection diagnostics before interpreting or rejecting them."""
    error = b""
    try:
        result = subprocess.run(argv, cwd="/", env=ENVIRONMENT, stdin=subprocess.DEVNULL,
                                shell=False, close_fds=True, capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as exc:
        error = (type(exc).__name__ + ": " + str(exc)).encode("utf-8", errors="backslashreplace")
        result = subprocess.CompletedProcess(argv, -1, getattr(exc, "stdout", None) or b"", getattr(exc, "stderr", None) or b"")
    if evidence_dir is not None:
        stem = hashlib.sha256(json.dumps(argv).encode()).hexdigest()
        records = {"stdout": result.stdout, "stderr": result.stderr, "launch-error": error,
                   "command.json": json.dumps({"argv": argv, "exit_code": result.returncode}).encode()}
        for name, data in records.items():
            data = data.encode() if isinstance(data, str) else data
            target = evidence_dir / (stem + "." + name)
            with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), "wb") as f:
                f.write(data)
    if result.returncode != 0:
        _unsupported("Startup inspection unavailable or exited unsuccessfully")
    try:
        return result.stdout.decode("utf-8") if isinstance(result.stdout, bytes) else result.stdout
    except UnicodeError:
        _unsupported("Unrecognised startup inspection encoding")


def inspect_runtime(evidence_dir=None, *, execution=False):
    """Inspect fixed imports and the active Mach-O dependency closure; never run a probe."""
    if sys.platform != "darwin" or not sysconfig.get_config_var("PYTHONFRAMEWORK"):
        _unsupported("Fixture startup assessment supports macOS framework CPython only")
    executable = Path(sys.executable).resolve(strict=True)
    prefix = Path(sys.base_prefix).resolve(strict=True)
    stdlib = Path(sysconfig.get_path("stdlib")).resolve(strict=True)
    try:
        output = _inspect_run([str(executable), *PYTHON_FLAGS, "-c", _EXECUTION_AUDIT if execution else _AUDIT], evidence_dir)
        audit = loads(output)
    except (OSError, subprocess.SubprocessError, ValueError):
        _unsupported("Fixed Python import assessment failed; no native fixture launch")
    if not isinstance(audit, dict) or set(audit) != {"executable", "prefix", "base_prefix", "version", "isolated", "no_site", "no_bytecode", "path", "files"}:
        _unsupported("Unrecognised Python startup assessment result")
    if (Path(audit["executable"]).resolve() != executable or
            Path(audit["prefix"]).resolve() != prefix or Path(audit["base_prefix"]).resolve() != prefix or
            not all(audit[k] == 1 for k in ("isolated", "no_site", "no_bytecode"))):
        _unsupported("Selected interpreter/startup isolation differs from assessment")
    if not stdlib.is_relative_to(prefix) or not executable.is_relative_to(prefix):
        _unsupported("Interpreter and standard library must share the selected framework prefix")
    origins = set()
    for name in audit["files"]:
        path = Path(name).resolve()
        if not path.is_relative_to(stdlib) or "site-packages" in path.parts:
            _unsupported("Fixed imports escaped the selected standard library")
        if path.is_file():
            origins.add(str(path))
    if any(not p or not Path(p).is_relative_to(prefix) or "site-packages" in Path(p).parts for p in audit["path"]):
        _unsupported("Unexpected Python import search path")
    graph, system = macho_closure([str(executable), *sorted(p for p in origins if p.endswith((".so", ".dylib")))], prefix, evidence_dir=evidence_dir)
    files = {p: sha(p) for p in sorted(origins | set(graph))}
    manifest = {"schema_version": 1, "platform": "darwin", "machine": platform.machine(),
                "executable": str(executable), "prefix": str(prefix), "stdlib": str(stdlib),
                "python_version": audit["version"], "python_flags": PYTHON_FLAGS.copy(),
                "import_path": audit["path"], "import_files": sorted(origins),
                "native_dependencies": graph, "system_dependencies": sorted(system), "files": files,
                "scope": ("Fixed execution-probe/packaged-CLI imports" if execution else "Fixed json/pathlib startup") + " and active Mach-O closure; OS shared-cache dependencies use :minimal. Native enforcement unverified."}
    validate_runtime(manifest)
    return manifest


def macho_closure(roots, prefix, *, _inspect=None, evidence_dir=None, architecture=None):
    """Reject unfamiliar loader-relative/external dependencies rather than widen reads."""
    def inspect(path):
        try:
            output = _inspect_run(["/usr/bin/otool", "-arch", architecture or platform.machine(), "-L", path], evidence_dir)
        except (OSError, subprocess.SubprocessError):
            _unsupported("Mach-O dependency inspection unavailable")
        found = re.findall(r"^\s+(.+?) \(compatibility version ", output, flags=re.MULTILINE)
        if not found:
            _unsupported("Unrecognised Mach-O dependency output")
        return sorted(set(found))
    inspect = inspect if _inspect is None else _inspect
    pending = list(roots); graph = {}; system = set()
    while pending:
        path = str(Path(pending.pop()).resolve(strict=True))
        if path in graph:
            continue
        if len(graph) >= 64 or not Path(path).is_relative_to(prefix):
            _unsupported("Native dependency escapes bounded framework assessment")
        deps = inspect(path); graph[path] = sorted(set(deps))
        for dep in deps:
            if dep.startswith(("/usr/lib/", "/System/Library/")):
                system.add(dep)  # OS shared-cache images need not be ordinary disk files.
            elif not dep.startswith("/"):
                _unsupported("Unresolved loader-relative dependency; Architecture feedback required")
            else:
                candidate = Path(dep).resolve(strict=True)
                if not candidate.is_relative_to(prefix):
                    _unsupported("External runtime dependency requires reassessment")
                pending.append(str(candidate))
    return graph, system


def validate_runtime(manifest):
    """Revalidate selected runtime identity and every observed file before native launch."""
    if (manifest["schema_version"] != 1 or manifest["platform"] != "darwin" or manifest["machine"] != platform.machine() or
            manifest["python_flags"] != PYTHON_FLAGS or
            Path(manifest["executable"]) != Path(sys.executable).resolve() or
            Path(manifest["prefix"]) != Path(sys.base_prefix).resolve() or
            Path(manifest["stdlib"]) != Path(sysconfig.get_path("stdlib")).resolve()):
        _unsupported("Runtime identity changed; repeat bounded startup assessment")
    prefix, stdlib = Path(manifest["prefix"]), Path(manifest["stdlib"])
    if not stdlib.is_relative_to(prefix) or not Path(manifest["executable"]).is_relative_to(prefix):
        _unsupported("Runtime paths escape selected framework")
    if set(manifest["files"]) != set(manifest["import_files"]) | set(manifest["native_dependencies"]):
        _unsupported("Runtime inventory is incomplete")
    if manifest["executable"] not in manifest["native_dependencies"]:
        _unsupported("Executable missing from native inventory")
    for name, digest in manifest["files"].items():
        path = Path(name)
        if (path.resolve(strict=True) != path or not path.is_relative_to(prefix) or
                "site-packages" in path.parts or sha(path) != digest):
            _unsupported("Runtime dependency changed or escaped assessed paths")
