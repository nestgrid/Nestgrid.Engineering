#!/usr/bin/env python3
"""Prepare shared-path native conformance; execute only in the reviewed supported context."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from eos.core.errors import EOSValidationError
from eos.runtime.adapters.codex_runtime_fixture import prepare_runtime_fixture, execute_runtime_fixture, _write


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", type=Path, required=True, help="Exact assessed native helper executable.")
    parser.add_argument("--execute", action="store_true", help="Reviewed supported-context synthetic run only; never enables genuine dispatch.")
    args = parser.parse_args(argv)
    try:
        plan = prepare_runtime_fixture(args.codex)
        result = execute_runtime_fixture(plan) if args.execute else {
            "schema_version": 1, "status": "prepared-only", "fixture_root": plan["fixture_root"],
            "helper_sha256": plan["helper_sha256"], "genuine_dispatch_enabled": False, "control_verification_complete": False}
        _write(Path(plan["fixture_root"]) / "observation.json", json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
        return 2 if result["status"] == "blocked" else 0
    except (EOSValidationError, OSError, ValueError) as exc:
        print(json.dumps({"status": "blocked", "failure_layer": "preparation", "error": type(exc).__name__,
            "message": str(exc), "genuine_dispatch_enabled": False, "control_verification_complete": False}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
