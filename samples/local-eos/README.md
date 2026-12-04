# Local EOS CLI sample

This sample is synthetic configuration and handover data shipped with EOS. It creates no approval, genuine work or three-handover credit.

From the repository root, using Python 3.12 or later:

```sh
state_dir=$(mktemp -d)
PYTHONPATH=src python3 -m eos context --root samples/local-eos --initiative sample --state-dir "$state_dir" --json
```

Copy the returned `snapshot_id` into the next command:

```sh
PYTHONPATH=src python3 -m eos start --root samples/local-eos --initiative sample --state-dir "$state_dir" --snapshot SNAPSHOT_ID --json
PYTHONPATH=src python3 -m eos status --root samples/local-eos --initiative sample --state-dir "$state_dir" --json
```

Status explains the blocked control/enrolment conditions. This sample cannot bootstrap real authority. `pause`, `resume` and `export` use the same root, initiative and state directory. Resume never retries uncertain work. Keep the private state directory for recovery; remove only your disposable sample state when finished.

See the [CLI quickstart](../../docs/guides/Local%20EOS%20CLI.md) for the actual EOS configuration, packaging and current limits.
