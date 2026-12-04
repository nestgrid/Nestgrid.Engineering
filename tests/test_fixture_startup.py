"""Offline startup/dependency assessment tests; no native helper is launched."""
import copy
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from eos.core.errors import EOSValidationError
from eos.runtime.adapters import codex_fixture_startup as startup


class FixtureStartupTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.prefix=Path(self.temp.name).resolve()/"framework";self.stdlib=self.prefix/"lib/python3.14"
        self.stdlib.mkdir(parents=True)
        self.exe=self.prefix/"bin/python";self.exe.parent.mkdir();self.exe.write_bytes(b"synthetic executable")
        self.lib=self.prefix/"Python";self.lib.write_bytes(b"synthetic shared runtime")
        self.module=self.stdlib/"json.py";self.module.write_bytes(b"synthetic module")
        self.extension=self.stdlib/"_json.so";self.extension.write_bytes(b"synthetic extension")
        self.audit={"executable":str(self.exe),"prefix":str(self.prefix),"base_prefix":str(self.prefix),
            "version":"synthetic", "isolated":1,"no_site":1,"no_bytecode":1,"path":[str(self.stdlib)],
            "files":[str(self.module),str(self.extension)]}
        self.graph={str(self.exe):[str(self.lib),"/usr/lib/libSystem.B.dylib"],
            str(self.lib):[str(self.lib),"/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation"],
            str(self.extension):["/usr/lib/libSystem.B.dylib"]}
        for target,value in [("sys.platform","darwin"),("sys.executable",str(self.exe)),("sys.base_prefix",str(self.prefix))]:
            p=patch('eos.runtime.adapters.codex_fixture_startup.'+target,value);p.start();self.addCleanup(p.stop)
        for target,value in [("sysconfig.get_path",str(self.stdlib)),("sysconfig.get_config_var","Python")]:
            p=patch('eos.runtime.adapters.codex_fixture_startup.'+target,return_value=value);p.start();self.addCleanup(p.stop)

    def run_inspection(self,argv,**kw):
        self.assertFalse(kw["shell"]);self.assertTrue(kw["close_fds"])
        self.assertEqual(kw["stdin"],subprocess.DEVNULL)
        self.assertEqual(kw["env"],startup.ENVIRONMENT)
        if argv[0] == str(self.exe):
            self.assertEqual(argv[1:4],["-I","-S","-B"])
            output=json.dumps(self.audit)
        else:
            self.assertEqual(argv[:3],["/usr/bin/otool","-arch",startup.platform.machine()])
            output=argv[-1]+":\n"+"".join("\t"+d+" (compatibility version 1.0.0, current version 1.0.0)\n" for d in self.graph[argv[-1]])
        return subprocess.CompletedProcess(argv,0,output,"")

    def inspect(self):
        with patch.object(startup.subprocess,"run",side_effect=self.run_inspection):
            return startup.inspect_runtime()

    def test_complete_fixed_import_and_native_closure_includes_shared_runtime(self):
        result=self.inspect()
        self.assertEqual(set(result["native_dependencies"]),set(self.graph))
        self.assertIn(str(self.lib),result["files"])
        self.assertIn(str(self.module),result["files"])
        self.assertEqual(len(result["system_dependencies"]),2)
        startup.validate_runtime(result)

    def test_stale_runtime_dependency_refuses_before_launch(self):
        result=self.inspect();self.lib.write_bytes(b"changed")
        with self.assertRaises(EOSValidationError):startup.validate_runtime(result)

    def test_unknown_platform_or_nonframework_is_unsupported(self):
        with patch.object(startup.sys,"platform","linux"),patch.object(startup.subprocess,"run") as run:
            with self.assertRaises(EOSValidationError):startup.inspect_runtime()
            run.assert_not_called()
        with patch.object(startup.sysconfig,"get_config_var",return_value=""):
            with self.assertRaises(EOSValidationError):startup.inspect_runtime()

    def test_unresolved_or_external_native_dependency_never_widens_read_scope(self):
        for dep in ("@rpath/Python","relative-library",str(Path(self.temp.name)/"outside")):
            with self.subTest(dep=dep):
                if dep.startswith("/"):Path(dep).write_bytes(b"outside")
                with self.assertRaises(EOSValidationError):
                    startup.macho_closure([str(self.exe)],self.prefix,_inspect=lambda p:[dep])

    def test_unexpected_import_or_search_path_is_rejected(self):
        for key,value in [("files",[str(self.exe)]),("path",["/unrelated-imports"]),("isolated",0),("prefix","/other")]:
            with self.subTest(key=key):
                old=copy.deepcopy(self.audit);self.audit[key]=value
                with self.assertRaises(EOSValidationError):self.inspect()
                self.audit=old

    def test_runtime_manifest_inventory_cannot_drop_required_hashes(self):
        result=self.inspect();del result["files"][str(self.lib)]
        with self.assertRaises(EOSValidationError):startup.validate_runtime(result)

    def test_missing_or_unknown_inspection_output_is_controlled_failure(self):
        for mode in ("failed-command","invalid-json","unknown-shape"):
            with self.subTest(mode=mode):
                def fake(argv,**kw):
                    if mode=="failed-command":raise subprocess.CalledProcessError(1,argv)
                    return subprocess.CompletedProcess(argv,0,"bad" if mode=="invalid-json" else "{}","")
                with patch.object(startup.subprocess,"run",side_effect=fake):
                    with self.assertRaises(EOSValidationError):startup.inspect_runtime()


    def test_inspection_failure_retains_private_raw_diagnostics_and_rejects_replay(self):
        evidence=Path(self.temp.name)/"private-evidence";evidence.mkdir(mode=0o700)
        def failed(argv,**kw):return subprocess.CompletedProcess(argv,1,b"partial stdout",b"synthetic private diagnostic\xff")
        with patch.object(startup.subprocess,"run",side_effect=failed):
            with self.assertRaises(EOSValidationError):startup._inspect_run(["fixed-inspection"],evidence)
            with self.assertRaises(FileExistsError):startup._inspect_run(["fixed-inspection"],evidence)
        self.assertEqual(next(evidence.glob("*.stderr")).read_bytes(),b"synthetic private diagnostic\xff")
        import stat
        for f in evidence.iterdir():self.assertEqual(stat.S_IMODE(f.stat().st_mode),0o600)

    def test_inspection_timeout_retains_partial_streams_and_exception(self):
        evidence=Path(self.temp.name)/"private-timeout";evidence.mkdir(mode=0o700)
        def timeout(argv,**kw):raise subprocess.TimeoutExpired(argv,15,output=b"partial",stderr=b"interrupted")
        with patch.object(startup.subprocess,"run",side_effect=timeout):
            with self.assertRaises(EOSValidationError):startup._inspect_run(["fixed-inspection"],evidence)
        self.assertEqual(next(evidence.glob("*.stdout")).read_bytes(),b"partial")
        self.assertEqual(next(evidence.glob("*.stderr")).read_bytes(),b"interrupted")
        self.assertIn(b"TimeoutExpired",next(evidence.glob("*.launch-error")).read_bytes())
