"""Codex-native protected profile files; no credentials are read or imported."""
import hashlib
import json
import os
from pathlib import Path
import stat
import uuid
from eos.core.errors import EOSValidationError
from eos.core.json_records import digest
from .codex_policy import PINNED_HELPER_SHA256, PINNED_PROVIDER_VERSION
from .codex_identity_configuration import identity_configuration
from .codex_configuration import toml_value
from .codex_account_probe import CodexAccountProbe


class CodexProviderProfile:
    adapter_id = "codex"
    provider_id = "codex-chatgpt"

    def __init__(self, controller):
        self.controller = controller
        self.probe = CodexAccountProbe()

    @staticmethod
    def _sha(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()

    @staticmethod
    def _private(path, directory=False):
        if path != path.resolve(strict=True) or path.is_symlink():
            raise EOSValidationError("Provider path changed or is unsafe", "denied")
        st=path.stat()
        if st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode)&0o077 or (not path.is_dir() if directory else not path.is_file()):
            raise EOSValidationError("Provider paths must remain private", "denied")

    def validate(self, p):
        directory=self.controller/'providers'/'codex'
        if p["home"]!=str(directory/'home') or p["configuration_file"]!=str(directory/'home/config.toml'):
            raise EOSValidationError("Provider profile escaped the controller", "denied")
        for path in (directory.parent,directory,Path(p["home"])): self._private(path,True)
        self._private(Path(p["configuration_file"]))
        executable=Path(p["executable"])
        if executable!=executable.resolve(strict=True) or self._sha(executable)!=p["executable_sha256"] or p["executable_sha256"]!=PINNED_HELPER_SHA256:
            raise EOSValidationError("Assessed provider executable changed", "unsupported-capability")
        cfg=identity_configuration(self.controller)
        expected="\n".join(json.dumps(k)+"="+toml_value(v) for k,v in cfg.items())+'\n'
        if (self._sha(Path(p["configuration_file"]))!=p["configuration_file_sha256"] or
                Path(p["configuration_file"]).read_text()!=expected or digest(cfg)!=p["configuration_sha256"]):
            raise EOSValidationError("Provider configuration changed", "conflicting-authority")
        if any(path.is_symlink() for path in Path(p["home"]).rglob('*')) or list(Path(p["home"]).rglob('auth.json')):
            raise EOSValidationError("Provider home contains unsupported links or file credentials", "denied")
        return p,cfg

    def prepare(self, executable, snapshot_id, principal_binding_id):
        executable=Path(executable).resolve(strict=True)
        if not executable.is_file() or self._sha(executable)!=PINNED_HELPER_SHA256:
            raise EOSValidationError("Only the assessed provider executable is supported", "unsupported-capability")
        directory=self.controller/'providers'/'codex'
        if directory.exists() or directory.is_symlink():
            raise EOSValidationError("Unrecorded provider preparation requires trusted inspection", "denied")
        parent=directory.parent
        parent.mkdir(mode=0o700,exist_ok=True);self._private(parent,True)
        directory.mkdir(mode=0o700);home=directory/'home';home.mkdir(mode=0o700)
        cfg=identity_configuration(self.controller)
        content="\n".join(json.dumps(k)+"="+toml_value(v) for k,v in cfg.items())+'\n'
        path=home/'config.toml'
        with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'w') as stream:
            stream.write(content);stream.flush();os.fsync(stream.fileno())
        p={"schema_version":1,"profile_id":uuid.uuid4().hex,"adapter_id":"codex","uid":os.getuid(),
           "principal_binding_id":principal_binding_id,"snapshot_id":snapshot_id,
           "executable":str(executable),"executable_sha256":PINNED_HELPER_SHA256,
           "pinned_provider_version":PINNED_PROVIDER_VERSION,"home":str(home),"configuration_file":str(path),
           "configuration_file_sha256":self._sha(path),"configuration_sha256":digest(cfg),"credential_store":"keyring"}
        return p

    @staticmethod
    def public(p):
        return {"provider_home":p["home"],"credential_store":p["credential_store"],
                "keyring_namespace_and_availability":"unverified"}
