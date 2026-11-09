"""Entry point for a sealed, one-shot native working-files observation packet."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def private(path, mode, *, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (path != path.resolve(strict=True) or not kind(info.st_mode) or
            info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != mode):
        raise ValueError("Private packet path or permissions differ")


def claim(archive, expected):
    packet = archive.parent
    manifest = packet / "manifest.json"
    private(packet, 0o700, directory=True)
    private(archive, 0o600)
    private(manifest, 0o600)
    if len(expected) != 64 or sha(manifest) != expected:
        raise ValueError("Packet manifest seal differs")
    document = json.loads(manifest.read_bytes())
    python = Path(sys.executable).resolve(strict=True)
    runtime_seal = document.get("runtime_manifest_sha256")
    if (document.get("schema_version") != 1 or document.get("packet") != str(packet) or
            document.get("archive_sha256") != sha(archive) or
            document.get("python") != str(python) or document.get("python_sha256") != sha(python) or
            document.get("uid") != os.getuid() or type(runtime_seal) is not str or
            len(runtime_seal) != 64 or any(c not in "0123456789abcdef" for c in runtime_seal)):
        raise ValueError("Packet path, archive or interpreter evidence differs")
    evidence = packet / "run"
    evidence.mkdir(mode=0o700)  # Exclusive; keep even if the process is interrupted.
    marker = evidence / "claim.json"
    with marker.open("x") as stream:
        json.dump({"manifest_sha256": expected, "source_revision": document["source_revision"],
                   "archive_sha256": document["archive_sha256"],
                   "runtime_manifest_sha256": runtime_seal, "uid": os.getuid()}, stream)
        stream.flush()
        os.fsync(stream.fileno())
    for path in (evidence, packet):
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    return evidence, runtime_seal


def main():
    os.umask(0o077)
    try:
        if len(sys.argv) != 2 or not sys.flags.isolated or not sys.flags.no_site or not sys.flags.dont_write_bytecode:
            raise ValueError("Exact isolated packet invocation required")
        evidence, runtime_seal = claim(Path(sys.argv[0]), sys.argv[1])
    except (KeyError, OSError, ValueError) as exc:
        print(json.dumps({"status": "blocked", "failure_layer": "durable-packet-admission",
                          "error_type": type(exc).__name__, "genuine_dispatch_enabled": False,
                          "control_verification_complete": False}))
        return 2
    from tests.native_working_files_observation import observe
    return observe(evidence, runtime_seal)


if __name__ == "__main__":
    raise SystemExit(main())
