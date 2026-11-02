#!/usr/bin/env python3
"""Prepare one synthetic execution-control checkpoint; explicit supported-context execution only."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from eos.runtime.adapters.codex_execution_fixture import prepare_execution_fixture, execute_execution_fixture


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", type=Path, required=True, help="Exact assessed Codex executable.")
    parser.add_argument("--execute", action="store_true", help="Supported-context synthetic execution only after review; exact configuration checks must pass first. Never enables genuine dispatch.")
    args = parser.parse_args(argv)
    try:
        plan = prepare_execution_fixture(args.codex)
        result = execute_execution_fixture(plan) if args.execute else {
            "schema_version": 1, "status": "prepared-only", "fixture_root": plan["fixture_root"],
            "helper_sha256": plan["helper_sha256"], "runtime_manifest_sha256": digest(plan["runtime"]),
            "genuine_dispatch_enabled": False, "control_verification_complete": False,
        }
        path = Path(plan["fixture_root"]) / "observation.json"
        with path.open("x") as output:
            path.chmod(0o600); output.write(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
        return 2 if result["status"] == "blocked" else 0
    except (EOSValidationError, OSError, ValueError) as exc:
        print(json.dumps({"status": "blocked", "failure_layer": "preparation", "error": type(exc).__name__,
                          "message": str(exc),
                          "genuine_dispatch_enabled": False, "control_verification_complete": False}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
