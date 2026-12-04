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
from .codex_identity_configuration import identity_configuration, legacy_identity_configuration
from .codex_configuration import toml_value
from .codex_account_probe import CodexAccountProbe
from .codex_provider_home import CodexProviderHome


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
        if st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode)&0o077 or (not directory and st.st_nlink != 1) or (not path.is_dir() if directory else not path.is_file()):
            raise EOSValidationError("Provider paths must remain private", "denied")

    def validate(self, p, *, allow_legacy=False, runtime=None):
        expected_version = runtime['version'] if runtime else PINNED_PROVIDER_VERSION
        expected_sha = runtime['executable_sha256'] if runtime else PINNED_HELPER_SHA256
        cfg = self._content(p, allow_legacy=allow_legacy, expected_version=expected_version)
        executable=Path(p['executable'])
        try:
            if (executable != executable.resolve(strict=True) or self._sha(executable) != p['executable_sha256'] or
                    p['executable_sha256'] != expected_sha):
                raise EOSValidationError('Assessed provider executable changed', 'unsupported-capability')
        except OSError as exc:
            raise EOSValidationError('Assessed provider executable unavailable', 'unsupported-capability') from exc
        return p,cfg

    def predecessor_content(self, p, descriptor):
        """Dedicated retained-provenance check, never an active native admission."""
        if (p['executable_sha256'] != descriptor['executable_sha256'] or
                p['pinned_provider_version'] != descriptor['version']):
            raise EOSValidationError('Retained runtime provenance changed', 'denied')
        return self._content(p, expected_version=descriptor['version'])

    def _content(self, p, *, allow_legacy=False, expected_version):
        version = p.get("configuration_version", 1)
        if type(version) is not int or version not in (1, 2) or (version == 1 and not allow_legacy):
            raise EOSValidationError("Native provider profile requires the supported versioned update", "unsupported-capability")
        if (p["schema_version"] != 1 or p["adapter_id"] != self.adapter_id or
                p["credential_store"] != "keyring" or p["pinned_provider_version"] != expected_version):
            raise EOSValidationError("Native provider profile contract changed", "denied")
        directory=self.controller/'providers'/'codex'
        if p["home"]!=str(directory/'home') or p["configuration_file"]!=str(directory/'home/config.toml'):
            raise EOSValidationError("Provider profile escaped the controller", "denied")
        for path in (directory.parent,directory,Path(p["home"])): self._private(path,True)
        self._private(Path(p["configuration_file"]))
        executable=Path(p["executable"])
        # Retained predecessor validation deliberately does not assert that the
        # old bytes are still installed. Only validate() admits native use.
        if not executable.is_absolute() or executable != executable.parent.resolve(strict=True) / executable.name or executable.is_symlink():
            raise EOSValidationError('Provider executable path changed', 'denied')
        cfg=(legacy_identity_configuration if version == 1 else identity_configuration)(self.controller)
        expected="\n".join(json.dumps(k)+"="+toml_value(v) for k,v in cfg.items())+'\n'
        if (self._sha(Path(p["configuration_file"]))!=p["configuration_file_sha256"] or
                Path(p["configuration_file"]).read_text()!=expected or digest(cfg)!=p["configuration_sha256"]):
            raise EOSValidationError("Provider configuration changed", "conflicting-authority")
        CodexProviderHome.validate(Path(p["home"]), executable)
        return cfg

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
        p={"schema_version":1,"configuration_version":2,"profile_id":uuid.uuid4().hex,"adapter_id":"codex","uid":os.getuid(),
           "principal_binding_id":principal_binding_id,"snapshot_id":snapshot_id,
           "executable":str(executable),"executable_sha256":PINNED_HELPER_SHA256,
           "pinned_provider_version":PINNED_PROVIDER_VERSION,"home":str(home),"configuration_file":str(path),
           "configuration_file_sha256":self._sha(path),"configuration_sha256":digest(cfg),"credential_store":"keyring"}
        return p

    @staticmethod
    def public(p):
        return {"provider_home":p["home"],"configuration_version":p.get("configuration_version",1),"credential_store":p["credential_store"],
                "keyring_namespace_and_availability":"unverified"}


    @staticmethod
    def configuration_bytes(cfg):
        return ("\n".join(json.dumps(k)+"="+toml_value(v) for k,v in cfg.items())+"\n").encode()

    def upgrade(self, old, snapshot_id):
        cfg = identity_configuration(self.controller)
        content = self.configuration_bytes(cfg)
        return {**old, "configuration_version": 2, "snapshot_id": snapshot_id,
                "configuration_sha256": digest(cfg),
                "configuration_file_sha256": hashlib.sha256(content).hexdigest()}

    def replace_for_update(self, old, new, repair_id):
        """Exact resumable v1 repair only; never read or write credentials."""
        if len(repair_id) != 32 or any(c not in "0123456789abcdef" for c in repair_id):
            raise EOSValidationError("Invalid profile update identity", "denied")
        old_bytes = self.configuration_bytes(legacy_identity_configuration(self.controller))
        new_bytes = self.configuration_bytes(identity_configuration(self.controller))
        path = Path(old["configuration_file"])
        self._private(path)
        self._private(path.parent, True)
        current = path.read_bytes()
        if current == old_bytes:
            self.validate(old, allow_legacy=True)
        elif current == new_bytes:
            self.validate(new)
        else:
            raise EOSValidationError("Profile changed outside the recorded update", "conflicting-authority")
        parent = self.controller / "providers/codex/updates"
        parent.mkdir(mode=0o700, exist_ok=True); self._private(parent, True)
        archive = parent / repair_id
        archive.mkdir(mode=0o700, exist_ok=True); self._private(archive, True)
        backup = archive / "before-config.toml"
        if backup.exists() or backup.is_symlink():
            self._private(backup)
            if backup.read_bytes() != old_bytes:
                raise EOSValidationError("Profile update backup changed", "conflicting-authority")
        else:
            if current != old_bytes:
                raise EOSValidationError("Replaced profile has no retained original", "denied")
            self._write_exclusive(backup, current)
            self._sync_directory(archive)
            self._sync_directory(parent)
            self._sync_directory(parent.parent)
        if current != new_bytes:
            staged = path.parent / (".eos-update-" + repair_id)
            if staged.exists() or staged.is_symlink():
                self._private(staged)
                if staged.read_bytes() != new_bytes:
                    raise EOSValidationError("Staged profile update changed", "conflicting-authority")
            else:
                self._write_exclusive(staged, new_bytes)
            # Refuse a third state immediately before the bounded replacement.
            self.validate(old, allow_legacy=True)
            os.replace(staged, path)
        self._sync_directory(path.parent)
        self.validate(new)
        return {"backup": str(backup), "backup_sha256": hashlib.sha256(old_bytes).hexdigest()}

    @staticmethod
    def _write_exclusive(path, content):
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), "wb") as stream:
            stream.write(content); stream.flush(); os.fsync(stream.fileno())

    @staticmethod
    def _sync_directory(path):
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
