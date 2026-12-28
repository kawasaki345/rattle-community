"""Exercise the checked Named comparison with a bounded stand-in for AnTT."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("bootstrap_named.py").resolve()
MODULES = ("Crate_core", "Imported_test2")
CHECKER = r"""#!/usr/bin/env python3
import json
import os
from pathlib import Path
import sys

root = Path.cwd()
action, *args = sys.argv[1:]
name = Path(args[-2] if action == "nf" else args[-1]).stem
with (root.parent / "calls").open("a") as log:
    print(json.dumps([str(root), os.environ.get("ANTT_CACHE_DIR"), action, args]), file=log)
if action == "nf":
    sys.stdout.buffer.write((root / (name + ".answer")).read_bytes())
else:
    print("check output", flush=True)
if (root / (action + "-fail")).exists():
    if root.name == "after":
        sys.stderr.buffer.write(b"truncated prefix" + b"x" * 70000 + b"\xffrefused\n")
    else:
        print("refused", file=sys.stderr)
    sys.exit(17)
print("successful checker noise", file=sys.stderr)
"""


@unittest.skipUnless(sys.platform == "linux", "requires an executable checker stand-in")
class BootstrapNamed(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="named comparison ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.checker = self.root / "fake antt"
        self.checker.write_text(CHECKER)
        self.checker.chmod(0o755)
        self.calls = self.root / "calls"
        self.projects = [self.root / side for side in ("before", "after")]
        self.caches = [self.root / (p.name + " cache") for p in self.projects]
        for project, cache in zip(self.projects, self.caches):
            cache.mkdir()
            (project / "src").mkdir(parents=True)
            (project / "antt-project.json").write_text('{"name": "Build"}\n')
            (project / "src/Lib.antt").write_text("".join(f"pub mod {m}\n" for m in MODULES))
            for name, count in zip(MODULES, (0, 19509)):
                (project / f"src/{name}.antt").write_text(
                    "from RattleStage0 use Named\nabbrev pub value : Named\n"
                    f"value = {project.name}_{name}\n"
                )
                # Joined modules need no raw WORK result. Only the stand-in reads .answer.
                data = (f"record {{failures = []; count = {count}; own = λ _. empty; "
                        "indexes = λ _. items}\n")
                (project / (name + ".answer")).write_bytes(data.encode("utf-8"))

    def compare(self, modules=MODULES, *, success=False, cap="3072"):
        self.calls.write_text("")
        command = [sys.executable, "-B", SCRIPT, *self.projects, *modules,
                   "--antt", self.checker, "--process-mib", cap,
                   "--before-cache", self.caches[0], "--after-cache", self.caches[1]]
        result = subprocess.run(command, cwd=self.root, capture_output=True, timeout=10,
                                env=dict(os.environ, ANTT_CACHE_DIR="inherited"))
        calls = [json.loads(line) for line in self.calls.read_text().splitlines()]
        self.diagnostics = result.stderr
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(result.stderr)
            expected = []
            for name in modules:
                data = (self.projects[0] / (name + ".answer")).read_bytes()
                expected.append(f"match {name} {len(data)} {hashlib.sha256(data).hexdigest()}\n")
            self.assertEqual(result.stdout, "".join(expected).encode())
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)
            self.assertTrue(result.stderr)
        return calls

    def test_checked_modules_use_separate_projects_caches_and_limits(self):
        for cap in ("3072", "512"):
            calls = iter(self.compare(success=True, cap=cap))
            for module in MODULES:
                for project, cache in zip(self.projects, self.caches):
                    for action in ("check", "nf"):
                        cwd, actual_cache, actual_action, args = next(calls)
                        self.assertEqual((cwd, actual_cache, actual_action),
                                         (str(project), str(cache), action))
                        tail = [f"src/{module}.antt"] + (["value"] if action == "nf" else [])
                        self.assertEqual(args[-len(tail):], tail)
                        flags = args[:-len(tail)]
                        if action == "nf":
                            flags.remove("--whole")
                        self.assertCountEqual(list(zip(flags[::2], flags[1::2])), [
                            ("-j", "1"), ("--step-limit", "400000000000"),
                            ("--memory-limit", "256GiB"), ("--process-memory", cap + "MiB"),
                        ])
                        self.assertEqual(len(flags), 8)
            self.assertEqual(list(calls), [])

    def test_refusal_even_after_matching_stdout(self):
        for project in self.projects:
            for action in ("check", "nf"):
                with self.subTest(project=project.name, action=action):
                    fault = project / (action + "-fail")
                    fault.touch()
                    calls = self.compare()
                    fault.unlink()
                    cwd, _, last_action, _ = calls[-1]
                    self.assertEqual((cwd, last_action), (str(project), action))
                    detail = self.diagnostics.decode("utf-8")
                    self.assertIn(f"{MODULES[0]} {project.name} {action} exited 17", detail)
                    self.assertIn("refused", detail)
                    self.assertNotIn("record {failures", detail)
                    self.assertNotIn("successful checker noise", detail)
                    if project.name == "after":
                        self.assertNotIn("truncated prefix", detail)
                        self.assertIn("\ufffdrefused", detail)
                        self.assertLessEqual(len(self.diagnostics), 8192 + 256)

    def test_long_crate_start(self):
        for project in self.projects:
            path = project / (MODULES[0] + ".answer")
            head, rest = path.read_bytes().split(b"count = ")
            path.write_bytes(head + b"count = " + b"9" * 180 + b";" + rest.split(b";", 1)[1])
        self.compare(success=True)

    def test_empty_failed_or_missing_header_on_both_sides(self):
        for data in (b"", b"[]\n", b"record {failures = [ invalid ]; count = 0; own = empty}\n",
                     b"record {failures = []; count = 01; own = empty}\n",
                     b"record {failures = []; count = 0; own = "):
            with self.subTest(data=data):
                for project in self.projects:
                    (project / (MODULES[0] + ".answer")).write_bytes(data)
                self.assertTrue(self.compare())

    def test_late_difference_beyond_first_chunk(self):
        for project in self.projects:
            path = project / (MODULES[-1] + ".answer")
            last = b"a" if project == self.projects[0] else b"b"
            path.write_bytes(path.read_bytes()[:-2] + b" " * (2 ** 20) + last + b"}\n")
        self.assertEqual(len(self.compare()), 8)
        self.assertIn(b"normal forms differ", self.diagnostics)

    def test_missing_or_empty_inputs_stop_before_first_check(self):
        for relative in ("antt-project.json", "src/Lib.antt", f"src/{MODULES[-1]}.antt"):
            with self.subTest(relative=relative):
                path = self.projects[1] / relative
                data = path.read_bytes()
                path.unlink()
                self.assertEqual(self.compare(), [])
                path.touch()
                self.assertEqual(self.compare(), [])
                path.write_bytes(data)
        self.checker.chmod(0o644)
        self.assertEqual(self.compare(), [])
        self.checker.unlink()
        self.assertEqual(self.compare(), [])

    def test_wrong_type_and_ambiguous_or_missing_registration(self):
        src = self.projects[1] / "src"
        module = src / f"{MODULES[-1]}.antt"
        valid = module.read_text()
        for invalid in (valid.replace("value : Named", "value : Part"),
                        valid.split("value =")[0], valid.replace("value =", "other =")):
            with self.subTest(invalid=invalid):
                module.write_text(invalid)
                self.assertEqual(self.compare(), [])
        module.write_text(valid)
        index = src / "Lib.antt"
        valid = index.read_text()
        for invalid in (valid + f"pub mod {MODULES[-1]}\n",
                        valid.replace(MODULES[-1], MODULES[-1] + "0")):
            with self.subTest(invalid=invalid):
                index.write_text(invalid)
                self.assertEqual(self.compare(), [])

    def test_aliases_cannot_share_a_project_or_cache(self):
        for paths in (self.projects, self.caches):
            original = paths[1]
            alias = self.root / (original.name + " alias")
            alias.symlink_to(paths[0], target_is_directory=True)
            for target in (paths[0], alias):
                with self.subTest(path=target):
                    paths[1] = target
                    self.assertEqual(self.compare(), [])
            paths[1] = original

        self.caches[0] = self.projects[1]
        self.assertEqual(self.compare(), [])

    def test_invalid_module_and_budget(self):
        # These names would pass the project and file checks in isolation.
        for project in self.projects:
            for name in ("Mir0", "Imported_a-b", "Crate_"):
                with (project / "src/Lib.antt").open("a") as index:
                    index.write(f"pub mod {name}\n")
                (project / f"src/{name}.antt").write_text("abbrev pub value : Named\nvalue = x\n")
        for names in ((), ("Mir0",), ("Crate_../x",), ("Imported_a-b",), ("Crate_",),
                      ("Crate_core", "Crate_core")):
            with self.subTest(names=names):
                self.assertEqual(self.compare(names), [])
        for cap in ("0", "01", "-1", "3GiB", str(1 << 44)):
            with self.subTest(cap=cap):
                self.assertEqual(self.compare(cap=cap), [])


if __name__ == "__main__":
    unittest.main()
