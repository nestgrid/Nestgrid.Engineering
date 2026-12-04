"""Strict JSON and stable record digests."""
import hashlib
import json
from .errors import EOSValidationError


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise EOSValidationError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def loads(text: str):
    try:
        value = json.loads(text, object_pairs_hook=_unique,
                          parse_constant=lambda value: (_ for _ in ()).throw(
                              EOSValidationError(f"Non-finite JSON value: {value}")))
        canonical(value).encode("utf-8", errors="strict")
        return value
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise EOSValidationError("Invalid JSON input") from exc


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False)


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def object_fields(value, required, optional=(), label="record"):
    if not isinstance(value, dict):
        raise EOSValidationError(f"{label} must be an object")
    missing = set(required) - value.keys()
    unknown = value.keys() - set(required) - set(optional)
    if missing or unknown:
        raise EOSValidationError(f"{label}: missing {sorted(missing)}, unknown {sorted(unknown)}")


def string(value, label):
    if not isinstance(value, str) or not value.strip():
        raise EOSValidationError(f"{label} must be a non-empty string")


def strings(value, label, nonempty=False):
    if not isinstance(value, list) or (nonempty and not value):
        raise EOSValidationError(f"{label} must be an array")
    for item in value:
        string(item, label)
    if len(set(value)) != len(value):
        raise EOSValidationError(f"{label} contains duplicates")
