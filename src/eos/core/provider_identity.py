"""Opaque observed provider references, never permission or entitlement evidence."""
from dataclasses import dataclass
import re
from .errors import EOSValidationError


@dataclass(frozen=True)
class ProviderIdentity:
    provider_id: str
    subject_sha256: str
    tenant_sha256: str
    audience_sha256: str

    def __post_init__(self):
        if not isinstance(self.provider_id, str) or re.fullmatch(r"[a-z][a-z0-9-]{0,79}", self.provider_id) is None:
            raise EOSValidationError("Invalid provider reference")
        for value in (self.subject_sha256, self.tenant_sha256, self.audience_sha256):
            if not isinstance(value, str) or re.fullmatch(r"[a-f0-9]{64}", value) is None:
                raise EOSValidationError("Invalid opaque identity reference")

    def as_dict(self):
        return {"provider_id": self.provider_id, "subject_sha256": self.subject_sha256,
                "tenant_sha256": self.tenant_sha256, "audience_sha256": self.audience_sha256}
