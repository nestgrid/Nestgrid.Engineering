#!/usr/bin/env python3
"""Prepare safe EOS control fixtures; native execution requires an explicit flag."""
import argparse
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from eos.core.errors import EOSValidationError
from eos.runtime.adapters.codex_control_fixture import prepare_fixture, execute_fixture


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", type=Path, help="Assessed local CLI binary; fingerprint must match.")
    parser.add_argument("--execute", action="store_true", help="Run the synthetic helper fixture in a supported context. Never enables genuine dispatch.")
    args = parser.parse_args(argv)
    helper = args.codex or shutil.which("codex")
    if not helper:
        parser.error("Codex unavailable; no install or fallback is attempted")
    try:
        plan = prepare_fixture(Path(helper))
        result = execute_fixture(plan) if args.execute else plan
        if args.execute:
            target = Path(plan["fixture_root"]) / "observation.json"
            target.write_text(json.dumps(result, indent=2) + "\n")
            target.chmod(0o600)
        print(json.dumps(result, indent=2))
        return 2 if result["status"] == "blocked" else 0
    except (EOSValidationError, OSError) as exc:
        print(json.dumps({"status": "blocked", "message": str(exc), "genuine_dispatch_enabled": False,
                          "control_verification_complete": False, "failure_layer": "local-checkpoint"}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
