"""Exercise opt-in bootstrap scheduling on Linux without invoking a compiler."""
from itertools import product
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest

RATTLE = Path(__file__).resolve().parents[1] / "rattle"
TRACE = """
crates() { printf '%s\\n' first second third fourth; }
nproc() { echo 4; }
worker() {
  printf '+%s\\n' "$1" >> events
  if [[ $1 = "$fail" ]]; then printf -- '-%s\\n' "$1" >> events; return 17; fi
  sleep 0.06
  printf -- '-%s\\n' "$1" >> events
}
source_step() { worker "$3.$4"; }
optimize_crate() { worker "$3.optimize"; }
trap 'echo exit >> events' EXIT
optimize cc out -O3
echo link >> events
"""


class BootstrapJobs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "rattle"
        for file in ("bootstrap.sh", "bootstrap/steps.sh", "bootstrap/antt-worker.sh", "bazel/rust.bzl",
                     "bootstrap/assembly-limits.sh", "bootstrap/assemble.sh", "bootstrap/modules.sh",
                     "bootstrap/recheck/recheck.sh", "compiler/antt-facade/src/lib.rs",
                     "bootstrap/image/allocator.rs",
                     "reference/stage0/stage0.sh", "reference/stage0/group-ends.sh"):
            target = self.root / file
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(RATTLE / file, target)
        # Copy the actual Rust source even when Git materialized the link as path text.
        shutil.copyfile(RATTLE / "third_party/llvm-libc/bootstrap/image/memory.rs",
                        self.root / "bootstrap/image/memory.rs")
        self.env = os.environ.copy()
        for key in ("RATTLE_BOOTSTRAP_JOBS", "JOBS", "CARGO_BUILD_JOBS", "RATTLE_BOOTSTRAP_SPLIT_MIR",
                    "RATTLE_BOOTSTRAP_MIR_GROUP", "RATTLE_BOOTSTRAP_MIR_RETRY", "RATTLE_BOOTSTRAP_SPLIT_NAMES",
                    "RATTLE_BOOTSTRAP_LIGHT_ANTT", "RATTLE_BOOTSTRAP_ANTT_MIB",
                    "RATTLE_BOOTSTRAP_TRIM_IMAGE", "RATTLE_BOOTSTRAP_SPLIT_ELAB", "RATTLE_BOOTSTRAP_PIECE_GROUP",
                    "RATTLE_BOOTSTRAP_SURVEY_BATCH", "MALLOC_CONF", "room", "JOB_MEMORY", "BATCH", "BATCH_BYTES"):
            self.env.pop(key, None)

    def shell(self, script, **env):
        return subprocess.run(
            ["bash", "-c", "set -euo pipefail\nsource bootstrap/steps.sh\nprepare_jobs\n" + script],
            cwd=self.root, env={**self.env, **env}, capture_output=True, text=True, timeout=15,
        )

    def test_reject_before_cleanup(self):
        marker = self.root / "build/stage1/old"
        marker.parent.mkdir(parents=True)
        marker.touch()
        for key in ("RATTLE_BOOTSTRAP_JOBS", "JOBS", "CARGO_BUILD_JOBS"):
            for bad in ("", "0", "-1", "02", " 2", "3+1", "10000", "2" * 100):
                env = {**self.env, "RATTLE_BOOTSTRAP_JOBS": "1", key: bad}
                result = subprocess.run(["bash", "bootstrap.sh"], cwd=self.root,
                                        env=env, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 2, (key, bad, result.stderr))
                self.assertIn(key + " must", result.stderr)
                self.assertTrue(marker.exists())

    def test_invalid_assembly_limits_before_cleanup(self):
        # Bound every entry point even if its preflight disappears.
        with (self.root / "bootstrap/steps.sh").open("a") as steps:
            steps.write("\ncrates() { :; }\nbuild_antt() { return 17; }\n")
        marker = self.root / "build/stage1/old"
        marker.parent.mkdir(parents=True)
        output = "build/rattle"
        (self.root / "cache").mkdir()
        (self.root / "crates").touch()
        env = {**self.env, "ANTT": "/bin/false", "ANTT_CORE": "/bin/false",
               "WORK": str(self.root / "work"), "TIME": "", "MIR": ""}
        entries = (
            ["bootstrap.sh"],
            ["reference/stage0/stage0.sh", "--unproved", "crates", output],
            ["bootstrap/assemble.sh", output],
            ["bootstrap/recheck/recheck.sh", "probe", output, "cache"],
        )
        invalid = ("0", "01", "+1", "-1", "1+1", " 1", "1 ", "1\n", "x", "9223372036854775808", "9" * 30)
        group = "RATTLE_BOOTSTRAP_PIECE_GROUP"
        survey = "RATTLE_BOOTSTRAP_SURVEY_BATCH"
        bad_settings = list(product(("BATCH", "BATCH_BYTES"), invalid))
        bad_settings.extend((group, value) for value in ("", "3", "5", "02", "0x2", "auto ", "AUTO", *invalid))
        bad_settings.extend((survey, value) for value in
                            ("", "1", "39", "040", "+40", " 40", "40 ", "40\n", "40+1", "0x40", *invalid))
        for args, (key, value) in product(entries, bad_settings):
            with self.subTest(entry=args[0], key=key, value=value):
                marker.write_text("stage")
                (self.root / output).write_text("installed")
                result = subprocess.run(["bash", *args], cwd=self.root, env={**env, key: value},
                                        capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(key + " must", result.stderr)
                self.assertEqual(marker.read_text(), "stage")
                self.assertEqual((self.root / output).read_text(), "installed")

        # Stop immediately after a successful preflight, before any assembly.
        with (self.root / "bootstrap/assembly-limits.sh").open("a") as limits:
            limits.write("\nexit 42\n")
        valid = ({}, {group: "1"}, {group: "2"}, {group: "4"}, {group: "auto"}, {"BATCH": "3"},
                 {survey: "40"}, {survey: "600", "BATCH": "3"}, {survey: "9223372036854775807"})
        for args, settings in product(entries, valid):
            with self.subTest(entry=args[0], settings=settings):
                result = subprocess.run(["bash", *args], cwd=self.root, env={**env, **settings},
                                        capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 42, result.stderr)

        # A supplied compiler skips the reference backend completely.
        (self.root / output).write_text("installed")
        (self.root / output).chmod(0o755)
        for settings in ({"BATCH": "0", "BATCH_BYTES": "-1"}, {group: "3"}, {survey: "39"}):
            with self.subTest(given=output, settings=settings):
                result = subprocess.run(["bash", "bootstrap.sh", output], cwd=self.root,
                                        env={**env, **settings}, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 17, result.stderr)
                self.assertIn("Stage 0", result.stdout)

        # Checking a claim without producing an executable also skips assembly.
        generate = self.root / "bootstrap/mounts/generate.sh"
        generate.parent.mkdir()
        generate.write_text("#!/bin/bash\nexit 17\n")
        generate.chmod(0o755)
        for settings in ({group: "3"}, {survey: "39"}):
            with self.subTest(check_only=settings):
                result = subprocess.run(["bash", "bootstrap/recheck/recheck.sh", "probe", "-", "cache"],
                                        cwd=self.root, env={**env, **settings}, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 17, result.stderr)

    def test_assembly_layout_limits(self):
        # A survey without new needs skips the split loop. Stop at the layout
        # invocation so this test never runs a potentially non-progressing loop.
        (self.root / "src").mkdir()
        (self.root / "src/Lib.antt").touch()
        (self.root / "bootstrap/imports").touch()
        antt = self.root / "antt"
        antt.write_text("""#!/bin/bash
[[ $1 == nf ]] || exit 1
echo '"code 1 8 8 0 main"'
""")
        antt.chmod(0o755)
        awk = self.root / "awk"
        awk.write_text("""#!/bin/bash
echo "$1 $2 $3 $4"
exit 42
""")
        awk.chmod(0o755)
        env = {**self.env, "ANTT": str(antt), "PATH": f"{self.root}:{self.env['PATH']}", "TIME": ""}
        maximum = "9223372036854775807"
        for batch, size in ((None, None), ("", ""), (None, "128"), ("3", None),
                            ("1", maximum), (maximum, "1"), ("7", "4096")):
            with self.subTest(batch=batch, size=size):
                limits = {"BATCH": batch, "BATCH_BYTES": size}
                settings = {k: v for k, v in limits.items() if v is not None}
                result = subprocess.run(["bash", "bootstrap/assemble.sh", "program"], cwd=self.root,
                                        env={**env, **settings}, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 42, result.stderr)
                self.assertEqual((self.root / "Layout").read_text(),
                                 f"-v batch={batch or 300} -v bytes={size or 300000}\n")

    def test_mir_group_before_cleanup(self):
        key = "RATTLE_BOOTSTRAP_MIR_GROUP"
        marker = self.root / "build/stage1/old"
        marker.parent.mkdir(parents=True)
        output = self.root / "build/rattle"
        (self.root / "crates").touch()
        (self.root / "cache").mkdir()
        # Stop at the first build action even if the preflight disappears.
        with (self.root / "bootstrap/steps.sh").open("a") as steps:
            steps.write("\ncrates() { :; }\nbuild_antt() { return 17; }\n")
        with (self.root / "bootstrap/modules.sh").open("a") as modules:
            modules.write("\nexit 17\n")
        for tree in ("reference", "bootstrap"):
            generate = self.root / tree / "mounts/generate.sh"
            generate.parent.mkdir()
            generate.write_text("#!/bin/bash\nexit 17\n")
            generate.chmod(0o755)

        # Run the actual version predicate on either side of the minimum.
        python = self.root / "python3"
        python.write_text("""#!/bin/bash
[[ $1 == -I && $2 == -B && $3 == -c ]] || exit 17
exec "$REAL_PYTHON" -I -B -c "import sys; sys.version_info = (3, $MINOR, 0); $4"
""")
        python.chmod(0o755)
        env = {**self.env, "REAL_PYTHON": shutil.which("python3"), "PATH": f"{self.root}:{self.env['PATH']}",
               "SKIPPED": "", "UNCOMPILED": "", "ANTT_CORE": "/bin/false", "MIR": ""}
        entries = (["bootstrap.sh"], ["reference/stage0/stage0.sh", "--unproved", "crates", output])

        def check(args, value, expected, minor=10, diagnostic=key, **settings):
            with self.subTest(entry=args[0], value=value, minor=minor, settings=settings):
                marker.write_text("stage")
                output.write_text("installed")
                output.chmod(0o755)
                if value is not None:
                    settings[key] = value
                result = subprocess.run(["bash", *args], cwd=self.root, env={**env, "MINOR": str(minor), **settings},
                                        capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, expected, result.stderr)
                if expected == 2:
                    self.assertIn(diagnostic, result.stderr)
                    self.assertEqual(marker.read_text(), "stage")
                    self.assertEqual(output.read_text(), "installed")

        for args, value in product(entries, (None, "1")):
            check(args, value, 17, minor=9)
        # A supplied compiler and paths starting after translation ignore this setting.
        for args in (["bootstrap.sh", output], ["bootstrap/assemble.sh", output],
                     ["bootstrap/recheck/recheck.sh", "probe", output, "cache"]):
            check(args, "3", 17, RATTLE_BOOTSTRAP_SPLIT_MIR="1", RATTLE_BOOTSTRAP_MIR_RETRY="bad")

        helpers = [self.root / "reference/stage0" / name for name in ("translated.py", "translate-groups.sh")]
        for helper in helpers:
            helper.write_text("# present\n")
        for args, value in product(entries, ("", "0", "3", "5", "-2", "+2", "02", " 2", "2 ", "2\n", "2+2")):
            check(args, value, 2)
        retry = "RATTLE_BOOTSTRAP_MIR_RETRY"
        for args in entries:
            for value in (None, "1", "2"):
                check(args, value, 2, diagnostic=retry, **{retry: "pairs"})
            for bad in ("", "0", "pair", "pairs ", "pairs\n", "single "):
                check(args, "4", 2, diagnostic=retry, **{retry: bad})
            check(args, None, 17, **{retry: "single"})
            check(args, "4", 17, **{retry: "pairs"})
            check(args, "4", 2, minor=9, **{retry: "pairs"})
        for args, value in product(entries, ("2", "4")):
            check(args, value, 17)
            check(args, value, 2, minor=9)
            for helper in helpers:
                with self.subTest(helper=helper.name):
                    helper.unlink()
                    check(args, value, 2)
                    helper.touch()
                    check(args, value, 2)
                    helper.write_text("# present\n")

    def test_split_option_before_cleanup(self):
        marker = self.root / "build/stage1/old"
        marker.parent.mkdir(parents=True)
        output = self.root / "build/rattle"
        (self.root / "crates").touch()
        # Stop at the first build action after a successful preflight.
        with (self.root / "bootstrap/steps.sh").open("a") as steps:
            steps.write("\ncrates() { :; }\nbuild_antt() { return 17; }\n")
        generate = self.root / "reference/mounts/generate.sh"
        generate.parent.mkdir()
        generate.write_text("#!/bin/bash\nexit 17\n")
        generate.chmod(0o755)
        entries = (["bootstrap.sh"], ["bootstrap.sh", output],
                   ["reference/stage0/stage0.sh", "--unproved", "crates", output])

        def check(key, value, expected, diagnostic=""):
            env = {**self.env, "SKIPPED": "", "UNCOMPILED": "", "WORK": str(self.root / "work")}
            if value is not None:
                env[key] = value
            for args in entries:
                with self.subTest(args=args, key=key, value=value, diagnostic=diagnostic):
                    marker.write_text("stage")
                    output.write_text("installed")
                    output.chmod(0o755)
                    result = subprocess.run(["bash", *args], cwd=self.root, capture_output=True,
                                            env=env, text=True, timeout=5)
                    self.assertEqual(result.returncode, expected, result.stderr)
                    if expected == 2:
                        self.assertIn(key + diagnostic, result.stderr)
                        self.assertEqual(marker.read_text(), "stage")
                        self.assertEqual(output.read_text(), "installed")

        names = "RATTLE_BOOTSTRAP_SPLIT_NAMES"
        helper = self.root / "reference/stage0/split-names.sh"
        for value in (None, "0"):
            check(names, value, 17)
        split_modes = ("1", "4", "auto", "rounds", "rounds4", "fixed-rounds",
                       "fixed-quarters", "fixed-six", "fixed-ten")
        for value in split_modes:
            check(names, value, 2, " needs")
        helper.mkdir()
        check(names, "fixed-quarters", 2, " needs")
        check(names, "fixed-six", 2, " needs")
        check(names, "fixed-ten", 2, " needs")
        helper.rmdir()
        helper.touch()
        for value in split_modes:
            check(names, value, 2, " needs")
        helper.write_text("# present\n")
        for value in split_modes:
            check(names, value, 17)
        for value in ("AUTO", " auto", "auto ", "automatic", "round", "ROUNDS", "rounds ",
                      "round4", "rounds04", "rounds4 ", "fixed", "fixed-round", "fixed-rounds ",
                      "fixed-quarter", "fixed-quarters4", "FIXED-QUARTERS", " fixed-quarters",
                      "fixed-quarters ", "fixed-quarters\n", "fixed-six ", "fixed-six\n",
                      "fixed-six6", "FIXED-SIX", "fixed-sixths", "fixed-10", "FIXED-TEN",
                      "fixed-ten ", "fixed-ten\n", " fixed-ten", "fixed-ten0"):
            check(names, value, 2, " must")
        for value in ("", "2", "01", "yes", "-1", "1 "):
            check("RATTLE_BOOTSTRAP_SPLIT_MIR", value, 2, " must")
            check(names, value, 2, " must")

    def test_split_order_and_failure(self):
        script = """
source reference/stage0/group-ends.sh
imports=$PWD/imports
touch "$imports"
evaluate() {
  read -r expression
  [[ $1 != "$fail" ]] || return 17
  printf '%s|%s|%s\\n' "$1" "${*:3}" "$expression"
  echo '[]' > "$1"
}
define() { cat > /dev/null; }
grouped_ends 123 """
        for count in (1, 8, 9, 16, 17):
            crates = [f"Crate_{i}" for i in range(count)]
            groups = [crates[i:i + 8] for i in range(0, count, 8)]
            result = self.shell(script + " ".join(crates), fail="", RATTLE_BOOTSTRAP_SPLIT_MIR="1")
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = result.stdout.splitlines()
            self.assertEqual(len(lines), len(groups) + 1)
            for i, members in enumerate(groups):
                last = str(i == len(groups) - 1).lower()
                self.assertTrue(lines[i].startswith(
                    f"GroupEnds{i}|{' '.join(members)}|group_ends 123 {members[0]} {last} "))
            names = [f"GroupEnds{i}" for i in range(len(groups))]
            self.assertEqual(lines[-1], f"Ends|{' '.join(names)}|{' ++ '.join(names)} ++ []")
        result = self.shell(script + " ".join(crates), fail="GroupEnds1")
        self.assertEqual(result.returncode, 17, result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 1)
        self.assertEqual(self.shell(script, fail="").returncode, 2)

    def cargo_fixture(self):
        antt = self.root.parent / "antt"
        antt.mkdir()
        for member in ("crates", "kernels", "tools"):
            (antt / member).mkdir()
        (antt / "Cargo.toml").write_text('[workspace]\nresolver = "3"\n')
        (antt / "Cargo.lock").write_text("version = 4\n")
        patch = Path("bootstrap/image/for-antt")
        shutil.copytree(RATTLE / patch, self.root / patch)
        for name, body in {
            "build/cargo/release/cargo": """printf 'cargo'
printf ' %q' "$@"
echo
if [[ $1 = build ]]; then
  echo "allocator ${MALLOC_CONF-unset}"
  echo "standalone jobs ${CARGO_BUILD_JOBS-unset}"
  # Simulate a resolver update. Each invocation must start from a fresh copy.
  [[ $PWD -ef $CARGO_TARGET_DIR/../../../antt ]]
  resolver=$CARGO_TARGET_DIR/antt/Cargo.lock
  [[ ! Cargo.lock -ef $resolver ]]
  cmp Cargo.lock "$resolver"
  echo '# local resolution' >> "$resolver"
  out=$CARGO_TARGET_DIR/x86_64-unknown-linux-musl/release
  mkdir -p "$out"
  touch "$out/antt"
else
  [[ ! -v CARGO_BUILD_JOBS && ! -v RATTLE_BOOTSTRAP_JOBS && ! -v RATTLE_BOOTSTRAP_SPLIT_ELAB ]]
  [[ ! -v MALLOC_CONF && ! -v RATTLE_BOOTSTRAP_TRIM_IMAGE && ! -v RATTLE_BOOTSTRAP_LIGHT_ANTT ]]
fi""",
            "reference/stage0/stage0.sh": """echo "jobs $JOBS"
printf 'sample\\n' | xargs -I {} bash -ec '"$ANTT" nf {} value'
""",
        }.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("#!/bin/bash\nset -eu\n" + body + "\n")
            path.chmod(0o755)

    def check_rejected_option(self, key, values):
        # If validation is skipped, stop immediately after the cleanup step.
        with (self.root / "bootstrap/steps.sh").open("a") as steps:
            steps.write("\ncrates() { :; }\nbuild_antt() { return 17; }\n")
        marker = self.root / "build/stage1/old"
        marker.parent.mkdir(parents=True)
        installed = self.root / "build/rattle"
        for value in values:
            for args in ([], ["build/rattle"]):
                with self.subTest(value=value, args=args):
                    marker.touch()
                    installed.write_text("installed")
                    installed.chmod(0o755)
                    result = subprocess.run(
                        ["bash", "bootstrap.sh", *args], cwd=self.root, capture_output=True,
                        env={**self.env, key: value}, timeout=5,
                    )
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn(key.encode() + b" must", result.stderr)
                    self.assertTrue(marker.exists())
                    self.assertTrue(installed.exists())

    def test_light_antt_reject_before_cleanup(self):
        self.check_rejected_option("RATTLE_BOOTSTRAP_LIGHT_ANTT", ("", "0", "2", "01", "yes", "1 ", "1\n"))

    def test_trim_image_reject_before_cleanup(self):
        self.check_rejected_option("RATTLE_BOOTSTRAP_TRIM_IMAGE", ("", "0", "2", "01", "yes", "1 ", "1\n"))

    def test_split_elab_reject_before_cleanup(self):
        self.check_rejected_option("RATTLE_BOOTSTRAP_SPLIT_ELAB", (
            "", "0", "2", "16", "01", "+1", "-1", "yes", " 1", "1 ", "1\n",
        ))

    def test_antt_memory_reject_before_cleanup(self):
        self.check_rejected_option("RATTLE_BOOTSTRAP_ANTT_MIB", (
            "", "0", "01", "-1", "+1", " 1", "1 ", "1\n", "1MiB", "1+1", "1000000", "9" * 100,
        ))

    def test_antt_memory_in_stage_one_children(self):
        # The real each/evaluate pipeline retries one failed job at 4 GiB,
        # then 8 GiB, then without a per-round limit. Stub the driver and AnTT.
        stage = self.root / "reference/stage0/stage0.sh"
        stage.write_text(r"""#!/bin/bash
set -euo pipefail
source bootstrap/modules.sh
echo "jobs $JOBS"
mkdir -p "$WORK/src"
cd "$WORK"
export imports=$PWD/imports
touch imports src/Lib.antt
"$ANTT" check --step-limit 400000000000 --memory-limit 256GiB proof.antt
evaluate_sample() { echo value | evaluate "$1" Type; }
export -f evaluate_sample
echo Sample | each evaluate_sample
""")
        stage.chmod(0o755)
        antt = self.root / "build/cargo/release/antt"
        antt.parent.mkdir(parents=True)
        antt.write_text(r"""#!/bin/bash
printf '%q ' "$@" >> trace
echo >> trace
if [[ $1 == nf && -n ${room:-} ]]; then echo partial; exit 17; fi
echo result
""")
        antt.chmod(0o755)
        for memory, jobs in ((None, None), (None, 4), (1, None), (5000, None), (5000, 4), (999999, 4)):
            with self.subTest(memory=memory, jobs=jobs):
                env = {"JOBS": "6", "CARGO_BUILD_JOBS": "3", "JOB_MEMORY": "4"}
                if memory:
                    env["RATTLE_BOOTSTRAP_ANTT_MIB"] = str(memory)
                if jobs:
                    env["RATTLE_BOOTSTRAP_JOBS"] = str(jobs)
                output = f"build/stage-{memory}-{jobs}"
                result = self.shell(
                    'crates() { :; }\necho "cargo ${cargo_jobs[*]}"\ncompile_with_antt ' + output, **env,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("cargo --jobs 3\n" if jobs else "cargo \n", result.stdout)
                self.assertIn(f"jobs {jobs or 6}\n", result.stdout)
                work = self.root / (output + ".work")
                self.assertEqual((work / "Sample").read_bytes(), b"result\n")
                trace = (work / "trace").read_text().splitlines()
                self.assertEqual(len(trace), 4)
                for index, room in enumerate((None, 4, 8, None)):
                    args = shlex.split(trace[index])
                    if memory or jobs:
                        self.assertIn("-j", args)
                        where = args.index("-j")
                        self.assertEqual(args[where:where + 2], ["-j", "1"])
                        del args[where:where + 2]
                    limit = f"{room}GiB" if room else None
                    if memory and (not room or memory < 1024 * room):
                        limit = f"{memory}MiB"
                    if limit:
                        self.assertIn("--process-memory", args)
                        where = args.index("--process-memory")
                        self.assertEqual(args[where:where + 2], ["--process-memory", limit])
                        del args[where:where + 2]
                    limits = ["--step-limit", "400000000000", "--memory-limit", "256GiB"]
                    expected = (["nf", "--whole", *limits, "src/StepSample.antt", "value"]
                                if index else ["check", *limits, "proof.antt"])
                    self.assertEqual(args, expected)

    def test_standalone_workspace(self):
        self.cargo_fixture()
        antt = self.root.parent / "antt"
        cargo = self.root / "build/cargo"
        standalone = cargo / "standalone"
        image = self.root / "bootstrap/image"
        links = {name: antt / name for name in ("crates", "kernels", "tools", "Cargo.toml", "Cargo.lock")}
        links["allocator"] = image

        def sources():
            return {path: path.read_bytes() for root in (antt, image)
                    for path in root.rglob("*") if path.is_file()}

        originals = sources()
        for attempt in ("fresh", "reuse"):
            with self.subTest(attempt=attempt):
                if attempt == "reuse":
                    # Recreate a stale link left by a copied build directory.
                    standalone.mkdir(parents=True, exist_ok=True)
                    (standalone / "crates").unlink(missing_ok=True)
                    (standalone / "crates").symlink_to(antt / "tools")
                result = self.shell("build_antt")
                self.assertEqual(result.returncode, 0, result.stderr)
                for name, source in links.items():
                    link = standalone / name
                    self.assertTrue(link.is_symlink(), name)
                    self.assertTrue(link.samefile(source), name)
                resolver = cargo / "antt/Cargo.lock"
                self.assertFalse(resolver.samefile(standalone / "Cargo.lock"))
                self.assertEqual(resolver.read_bytes(), b"version = 4\n# local resolution\n")
                self.assertEqual(sources(), originals)

    def test_light_antt_driver(self):
        self.check_driver_arguments((*flags, None) for flags in product((False, True), repeat=4))

    def test_cargo_only_image_jobs(self):
        values = ("1", "3", "-1", "default", "+2", "01", "", "2 --locked")
        self.check_driver_arguments((False, False, trim, False, cargo)
                                    for trim, cargo in product((False, True), values))

    def test_split_elab_driver(self):
        self.check_driver_arguments([
            # Supplied compiler, light checker, image allocator, global cap, Cargo jobs.
            (False, False, False, False, None),
            (True, False, False, False, None),
            (False, True, True, True, "1"),
            (True, False, False, True, None),
            (False, False, False, False, "3"),
            (True, True, True, False, "1"),
        ], split_elab=True)

    def check_driver_arguments(self, cases, *, split_elab=False):
        # Keep the driver's real build_antt and build_image functions.
        self.cargo_fixture()
        generate = self.root / "bootstrap/mounts/generate.sh"
        generate.parent.mkdir()
        generate.write_text("#!/bin/bash\nexit 0\n")
        generate.chmod(0o755)
        with (self.root / "bootstrap/steps.sh").open("a") as steps:
            steps.write("""
crates() { :; }
generate_sources() { :; }
compile_with_antt() { echo "reference $*"; }
compile() { echo "given $*"; }
compile_with_prover() { touch build/stage2/{antt.shims,rattle.imports}; }
lay_out_image() { mkdir -p "$workspace"; touch "$workspace/Cargo.lock"; }
link() { touch "$2/$3"; }
optimize() { :; }
""")
        target = "x86_64-unknown-linux-musl"
        cargo = self.root / "build/cargo"
        given = self.root / "given"
        given.write_text("supplied")
        given.chmod(0o755)
        flags = ["--config", "profile.release.lto=false", "--config", "profile.release.codegen-units=16"]
        allocator = ["--config", "env.MALLOC_CONF='narenas:1,dirty_decay_ms:0,muzzy_decay_ms:0'"]
        for prebuilt, light, trim, capped, cargo_jobs in cases:
            with self.subTest(prebuilt=prebuilt, light=light, trim=trim, capped=capped, cargo_jobs=cargo_jobs):
                env = self.env.copy()
                if cargo_jobs is not None:
                    env["CARGO_BUILD_JOBS"] = cargo_jobs
                jobs = ["--jobs", str(min(2, int(cargo_jobs or "2")))] if capped else []
                if capped:
                    env["RATTLE_BOOTSTRAP_JOBS"] = "2"
                    env["MALLOC_CONF"] = "narenas:3"
                image_options = jobs.copy()
                if trim:
                    env["RATTLE_BOOTSTRAP_TRIM_IMAGE"] = "1"
                    image_options.extend(allocator)
                if split_elab:
                    env["RATTLE_BOOTSTRAP_SPLIT_ELAB"] = "1"
                    image_options.extend(["--config", "profile.release.package.antt-elab.codegen-units=16"])
                if cargo_jobs is not None and not capped:
                    # Cargo parses even malformed limits as one argument.
                    image_options.append(f"--jobs={cargo_jobs}")
                if light:
                    env["RATTLE_BOOTSTRAP_LIGHT_ANTT"] = "1"
                result = subprocess.run(
                    ["bash", "bootstrap.sh", *([str(given)] if prebuilt else [])],
                    cwd=self.root, capture_output=True, text=True, env=env, timeout=5,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual([line for line in result.stdout.splitlines() if line.startswith("allocator ")],
                                 ["allocator " + env.get("MALLOC_CONF", "unset")])
                lines = [shlex.split(line) for line in result.stdout.splitlines()
                         if line.startswith(("cargo ", "reference ", "given "))]
                self.assertIn("standalone jobs " + env.get("CARGO_BUILD_JOBS", "unset"),
                              result.stdout.splitlines())
                self.assertEqual(lines, [
                    ["cargo", "build", *jobs, "--release", "--package", "antt", "--target", target,
                     *(flags if prebuilt or light else []),
                     "--manifest-path", str(cargo / "standalone/Cargo.toml"),
                     "--config", f"resolver.lockfile-path='{cargo}/antt/Cargo.lock'",
                     "--config", f"patch.crates-io.mimalloc.path='{cargo}/standalone/allocator/for-antt'"],
                    ["given", str(given), "build/stage1", "compiler/cli/bootstrap"] if prebuilt
                    else ["reference", "build/stage1/bootstrap"],
                    ["cargo", "rustc", *image_options,
                     "--release", "--offline", "--target", target,
                     "--target-dir", str(cargo), "--manifest-path", str(cargo / "image/Cargo.toml"),
                     "--bin", "image", "--", "-Lnative=.", "-Clink-arg=--build-id=sha1"],
                ])

    def test_cargo_and_reference(self):
        self.cargo_fixture()
        script = r"""
build_antt
lay_out_image() {
  mkdir -p "$workspace" build/stage2
  touch "$workspace/Cargo.lock" build/stage2/{antt.shims,rattle.imports}
}
build_image
printf '#!/bin/bash\necho "antt $*"\n' > build/cargo/release/antt
crates() { :; }
compile_with_antt build/stage1
"""
        for jobs, legacy, cargo, expected in (
            ("2", "8", "6", (2, 2)), ("3", "1", "2", (1, 2)), ("9999", "1", "1", (1, 1))
        ):
            result = self.shell(script, RATTLE_BOOTSTRAP_JOBS=jobs, JOBS=legacy, CARGO_BUILD_JOBS=cargo)
            self.assertEqual(result.returncode, 0, result.stderr)
            for action in ("build", "rustc"):
                self.assertIn(f"cargo {action} --jobs {expected[1]} --release", result.stdout)
            self.assertIn(f"jobs {expected[0]}\nantt nf sample value -j 1\n", result.stdout)
            self.assertRegex(result.stderr, rf"reference jobs: {expected[0]} \(JOBS={legacy}, "
                                           rf"memory estimate=[0-9]+, CPUs=[0-9]+, ceiling={jobs}\)")

        # With JOBS unset a high ceiling must preserve the smaller automatic estimate.
        result = self.shell("nproc() { echo 1; }\n" + script, RATTLE_BOOTSTRAP_JOBS="8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("jobs 1\nantt nf sample value -j 1\n", result.stdout)
        self.assertRegex(result.stderr, r"reference jobs: 1 \(JOBS=auto, memory estimate=[0-9]+, CPUs=1, ceiling=8\)")

    def test_automatic_reference_ceiling(self):
        # Keep both host estimates and the cgroup probe independent of the runner.
        script = r"""
crates() { :; }
nproc() { echo "$TEST_CPUS"; }
awk() {
  if [[ ${!#} == /proc/meminfo ]]; then
    command awk "${@:1:$#-1}" meminfo
  else
    command awk "$@"
  fi
}
compile_with_antt stage1
"""
        stage = self.root / "reference/stage0/stage0.sh"
        stage.write_text('#!/bin/bash\necho "$JOBS"\n')
        stage.chmod(0o755)
        helper = self.root.parent / "app/bootstrap_resources.py"
        helper.parent.mkdir()
        probe = """import os
import sys
print("probe", sys.argv[1:], file=sys.stderr)
if not (sys.flags.isolated and sys.dont_write_bytecode):
    sys.exit(2)
sys.stdout.write(os.environ["TEST_OUTPUT"])
sys.exit(int(os.environ["TEST_STATUS"]))
"""
        large = {"TEST_FIT": "11000", "TEST_CPUS": "12000"}
        cases = [
            ("1\n", 1, {}), ("3\n", 3, {}), ("9999\n", 9999, large),
            ("10000\n", 11000, large), ("8\n", 6, {}), ("9\n", 4, {"TEST_CPUS": "4"}),
            ("2\n", 2, {"RATTLE_BOOTSTRAP_JOBS": "5"}),
            ("5\n", 3, {"RATTLE_BOOTSTRAP_JOBS": "3"}),
            ("1\n", 7, {"JOBS": "7"}),
            ("1\n", 4, {"JOBS": "7", "RATTLE_BOOTSTRAP_JOBS": "4"}),
            ("4\n", 1, {"TEST_FIT": ""}), ("1\n", 6, {"TEST_STATUS": "17"}),
            ("", 6, {}), (None, 6, {}),
            # A smaller process budget must not raise the automatic estimate.
            ("8\n", 6, {"JOB_MEMORY": "2"}), ("8\n", 6, {"JOB_MEMORY": "4"}),
            (None, 1, {"JOB_MEMORY": "8GiB"}), (None, 1, {"JOB_MEMORY": "2+6"}),
            (None, 1, {"JOB_MEMORY": "08"}), (None, 1, {"JOB_MEMORY": "9" * 30}),
            (None, 3, {"JOB_MEMORY": "8"}), (None, 3, {"JOB_MEMORY": "6", "TEST_FIT": "5"}),
            (None, 1, {"JOB_MEMORY": "32"}),
            ("2\n", 2, {"JOB_MEMORY": "8"}), ("1\n", 3, {"JOB_MEMORY": "8", "TEST_STATUS": "17"}),
            ("8\n", 2, {"JOB_MEMORY": "8", "TEST_CPUS": "2"}),
            ("8\n", 2, {"JOB_MEMORY": "8", "RATTLE_BOOTSTRAP_JOBS": "2"}),
            ("1\n", 7, {"JOB_MEMORY": "8", "TEST_FIT": "1", "JOBS": "7"}),
            ("1\n", 4, {"JOB_MEMORY": "8", "TEST_FIT": "1", "JOBS": "7", "RATTLE_BOOTSTRAP_JOBS": "4"}),
        ]
        for bad in ("0", "-1", "01", "+2", "1+1", " 2", "2 ", "x", "1\n2", "9" * 40):
            cases.append((bad + "\n", 6, {}))
        for output, expected, options in cases:
            with self.subTest(output=output, options=options):
                settings = dict(TEST_CPUS="8", TEST_FIT="6", TEST_OUTPUT=output or "", TEST_STATUS="0")
                settings.update(options)
                fit = settings["TEST_FIT"]
                memory = f"MemAvailable: {int(fit) * 4300000} kB\n" if fit else "MemTotal: 999999 kB\n"
                (self.root / "meminfo").write_text(memory)
                if output is None:
                    helper.unlink(missing_ok=True)
                else:
                    helper.write_text(probe)
                result = self.shell(script, **settings)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, f"{expected}\n", result.stderr)
                raw = settings.get("JOB_MEMORY", "4")
                budget = int(raw) if raw.isdigit() and not raw.startswith("0") and len(raw) <= 9 else None
                if output is None or "JOBS" in settings:
                    self.assertNotIn("probe ", result.stderr)
                else:
                    args = ["--reference-ceiling"]
                    if budget and budget > 4:
                        args.extend(["--worker-gib", str(budget)])
                    self.assertIn(f"probe {args}\n", result.stderr)
                estimate = max(1, int(fit or 1) * 4 // max(4, budget)) if budget else 1
                self.assertIn(f"reference jobs: {expected} (JOBS={settings.get('JOBS', 'auto')}, "
                              f"memory estimate={estimate}, CPUs={settings['TEST_CPUS']}, "
                              f"ceiling={settings.get('RATTLE_BOOTSTRAP_JOBS', 'none')}", result.stderr)

    def check_trace(self, cap, fail=""):
        events = self.root / "events"
        events.write_text("")
        settings = {"RATTLE_BOOTSTRAP_JOBS": str(cap)} if cap else {}
        result = self.shell(TRACE, fail=fail, **settings)
        self.assertEqual(result.returncode == 0, not fail, result.stderr)
        running, completed = set(), set()
        for event in events.read_text().splitlines():
            if event.startswith("+"):
                name = event[1:]
                self.assertNotIn(name, running | completed)
                if name.endswith(".optimize"):
                    self.assertEqual(len([k for k in completed if not k.endswith(".optimize")]), 12)
                running.add(name)
                if cap:
                    self.assertLessEqual(len(running), cap)
            elif event.startswith("-"):
                running.remove(event[1:])
                completed.add(event[1:])
            else:
                self.assertFalse(running, (event, running))
        if fail:
            self.assertIn(fail, completed)
            self.assertNotIn("link", events.read_text())
        else:
            self.assertEqual(len(completed), 16)
            self.assertIn("link", events.read_text())

    def test_failed_dependency_reads_stop_before_dispatch(self):
        # A command substitution in a for list can hide the producer's exit
        # status. Record any consumer, including the ones run in a subshell.
        script = r"""
: > events
partial() {
  printf '%s\n' core incomplete
  echo "injected failure" >&2
  return 17
}
dependencies() { partial; }
crates() {
  if [[ $entry == optimize && ! -s events ]]; then
    # Let compile finish, then fail the second graph read in optimize.
    echo ready
    return 0
  fi
  partial
}
root() { echo "$1/src/lib.rt"; }
step() { echo "$3.$4" >> events; }
case $entry in
  source_step) source_step cc out app object ;;
  compile|optimize)
    source_step() { echo "$3.$4" >> events; }
    optimize_crate() { echo "$3.optimize" >> events; }
    if [[ $entry == compile ]]; then compile cc out app; else optimize cc out -O3; fi ;;
  optimize_crate) optimize_crate cc out app -O3 ;;
esac
"""
        for entry, cap in product(("source_step", "compile", "optimize", "optimize_crate"), (None, "2")):
            with self.subTest(entry=entry, cap=cap):
                settings = {"RATTLE_BOOTSTRAP_JOBS": cap} if cap else {}
                result = self.shell(script, entry=entry, **settings)
                events = (self.root / "events").read_text().splitlines()
                expected = []
                if entry == "optimize":
                    expected = ["ready.bodies", "ready.interface", "ready.codegen-interface"]
                self.assertIn("injected failure", result.stderr)
                self.assertNotEqual(result.returncode, 0, events)
                self.assertCountEqual(events, expected)

    def test_conditional_compile_failure_drains_workers(self):
        # Testing a function in an if disables Bash's implicit exit on error
        # throughout the call. Mark the actual return, before the shell exits.
        script = r"""
: > events
crates() { echo app; }
source_step() {
  if [[ $4 == "$fail" ]]; then echo "$4 failed" >> events; return 17; fi
  if [[ $4 != codegen-interface ]]; then sleep 0.1; fi
  echo "$4 finished" >> events
}
step() { echo "$4" >> events; }
optimize_crate() { echo optimize >> events; }
if "$entry" cc out; then status=0; else status=$?; fi
echo returned >> events
exit "$status"
"""
        for entry, first in (("compile_with_prover", "object"), ("optimize", "bodies")):
            for fail, cap in product(("codegen-interface", "interface"), (None, "3")):
                with self.subTest(entry=entry, fail=fail, cap=cap):
                    settings = {"RATTLE_BOOTSTRAP_JOBS": cap} if cap else {}
                    result = self.shell(script, entry=entry, fail=fail, **settings)
                    events = (self.root / "events").read_text().splitlines()
                    self.assertNotEqual(result.returncode, 0, events)
                    self.assertEqual(events[-1], "returned", events)
                    self.assertCountEqual(events[:-1], [
                        step + (" failed" if step == fail else " finished")
                        for step in (first, "interface", "codegen-interface")
                    ])

    def test_worker_ceiling(self):
        for cap in (1, 2, 3, None):
            with self.subTest(cap=cap):
                self.check_trace(cap)

    def test_other_tools_source_steps_without_enabling_bootstrap_options(self):
        result = subprocess.run(
            ["bash", "-c", "set -euo pipefail\nsource bootstrap/steps.sh\n" + TRACE],
            cwd=self.root, env={**self.env, "RATTLE_BOOTSTRAP_JOBS": "invalid", "fail": ""},
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("link", (self.root / "events").read_text())

    def test_failure_drains_siblings(self):
        for step in ("bodies", "interface", "codegen-interface", "optimize"):
            with self.subTest(step=step):
                self.check_trace(3, f"first.{step}")


if __name__ == "__main__":
    unittest.main()
