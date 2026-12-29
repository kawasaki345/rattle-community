"""Exercise Stage 0 MIR scheduling with a stand-in for AnTT on Linux."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


RATTLE = Path(__file__).resolve().parents[1] / "rattle"
RECORD = "record {failures = []; skipped = []; definitions = []}"
INVALID_GROUPS = ("failed", "truncated", "failure", "missing", "step_limit", "similar", "wrong_status")
PAIR_RETRY = "MIR: Together0 reached the process memory limit, retrying in pairs"
SINGLE_RETRY = "MIR: {} reached the process memory limit, retrying individual batches"
# antt-cli's out_of_room reports whole MiB, so both numbers can be equal.
OUT_OF_ROOM = (
    "antt: out of room: this process holds 4096 MiB of memory, over its limit of 4096 MiB "
    "(--process-memory SIZE; by default nine tenths of the machine's memory, or of the "
    "container's). antt stops here, and reports and saves nothing more. This is no verdict on "
    "any text: a run with more room, or with a smaller -j N where the command takes one, may "
    "go through. If one declaration takes the memory, a --memory-limit SIZE well under this "
    "limit, where the command takes one, stops that declaration alone, and the run then names "
    "it; but first it checks again each imported module that was cached under a larger one"
)
ANTT = r"""#!/bin/bash
set -eu
if [[ $1 = check ]]; then exit 0; fi
[[ $1 = nf && ${!#} = value ]]
module=${@: -2:1}
name=${module#src/Step}
name=${name%.antt}
case $name in
  Crate_core) echo 'record {failures = []; count = 0;}' ;;
  Crate_app) echo 'record {failures = []; count = 5;}' ;;
  Ends|GroupEnds0) echo "$CUTS" ;;
  Main) echo 1 ;;
  Mir*|Together*)
    # Record the actual process limit, not just the worker environment.
    cap=serial
    while (($#)); do
      if [[ $1 = --process-memory ]]; then
        [[ $cap = serial ]]
        cap=$2
        shift
      fi
      shift
    done
    [[ $cap = ${room:-serial} ]]
    echo "$name $cap" >> trace
    if [[ $name = Mir* ]]; then
      if [[ $name = Mir1 && $MODE = late_duplicate ]]; then echo 'pub mod StepMir1' >> src/Lib.antt; fi
      echo "$RECORD"
      if [[ $MODE = member_failed ]]; then exit 17; fi
      exit 0
    fi
    tail -n 1 "$module" >> "$name.terms"
    # Refuse the parent and vary one of its children.
    if [[ $MODE = pair_* || $MODE = first_failed ]]; then
      case $name in
        Together0|Together5) MODE=memory ;;
        TogetherPair0) if [[ $MODE = first_failed ]]; then MODE=failed; fi ;;
        TogetherPair2) MODE=${MODE#pair_} ;;
      esac
    fi
    case $MODE in
      memory|member_failed|wrong_status)
        printf 'record {failures = []; skipped = [1]; definitions = []} ∷ record {'
        echo "$OUT_OF_ROOM" >&2
        if [[ $MODE = wrong_status ]]; then exit 17; fi
        exit 3 ;;
      step_limit) echo 'antt: step limit exceeded' >&2; exit 3 ;;
      similar) echo "note: $OUT_OF_ROOM" >&2; exit 3 ;;
    esac
    n=$(grep -o 'translate_batch Seen_' "$module" | wc -l)
    for ((i=0; i<n; i++)); do
      if [[ $MODE = failure && $i = 1 ]]; then
        printf 'record {failures = (1 ∷ []); skipped = []; definitions = []} ∷ '
      elif [[ $MODE = missing && $i = 1 ]]; then
        printf 'record {failures = []; skipped =  ∷ []; definitions = []} ∷ '
      else
        printf '%s ∷ ' "$RECORD"
      fi
    done
    if [[ $MODE = truncated ]]; then exit 0; fi
    echo '[]'
    if [[ $MODE = failed || ( $MODE = retry && -n ${room:-} ) ]]; then exit 17; fi ;;
  *) echo '[]' ;;
esac
"""


class MirGroups(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = root = Path(tmp.name)
        for folder in ("reference", "bootstrap"):
            mounts = root / folder / "mounts"
            mounts.mkdir(parents=True)
            (mounts / "generate.sh").symlink_to("/bin/true")
        stage = root / "reference/stage0"
        stage.mkdir()
        for pattern in ("*.sh", "*.py", "imports"):
            for path in (RATTLE / "reference/stage0").glob(pattern):
                shutil.copy(path, stage)
        for name in ("modules.sh", "assembly-limits.sh"):
            shutil.copy(RATTLE / "bootstrap" / name, root / "bootstrap")
        (root / "reference/antt-project.json").touch()
        for crate in ("core", "app"):
            (root / crate).mkdir()
            (root / crate / "lib.rt").touch()
        for name, text in (("antt", ANTT), ("bootstrap/assemble.sh", "#!/bin/bash\nexit 42\n")):
            path = root / name
            path.write_text(text, encoding="utf-8")
            path.chmod(0o755)

    def drive(self, name, width, *, split=0, count=8, jobs=1, mode="normal", retry=None):
        self.work = work = self.root / name
        work.mkdir(exist_ok=True)
        (work / "trace").write_text("")
        crates = "core core/lib.rt\n" + ("app app/lib.rt core\n" if count > 5 else "")
        (self.root / "crates").write_text(crates)
        # Nonuniform ranges keep a cut ID distinct from its ordinal.
        cuts = [0, 1, 2, 3, 4, 5, 8, 11, 15, 17][:count + 1]
        self.ranges = list(zip(cuts, cuts[1:]))
        env = dict(PATH=os.environ["PATH"], ANTT=str(self.root / "antt"), WORK=str(work),
                   JOBS=str(jobs), RATTLE_BOOTSTRAP_SPLIT_MIR=str(split), MODE=mode,
                   OUT_OF_ROOM=OUT_OF_ROOM,
                   CUTS=" ∷ ".join(map(str, cuts)) + " ∷ []", RECORD=RECORD)
        if any((self.root / tool).is_file() for tool in ("sed", "grep")):
            env["PATH"] = f"{self.root}:{env['PATH']}"
        if width is not None:
            env["RATTLE_BOOTSTRAP_MIR_GROUP"] = str(width)
        if retry is not None:
            env["RATTLE_BOOTSTRAP_MIR_RETRY"] = retry
        if mode == "bad_option":
            (self.root / "program").write_bytes(b"keep")
        result = subprocess.run(
            ["bash", "reference/stage0/stage0.sh", "--unproved", "crates", "program"],
            cwd=self.root, env=env, capture_output=True, text=True, timeout=20,
        )
        self.assertNotIn("MIR: Together", result.stdout)
        self.stderr = result.stderr
        self.retries = [line for line in result.stderr.splitlines() if line.startswith("MIR: Together")]
        self.calls = (work / "trace").read_text().splitlines()
        if mode == "bad_option":
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("RATTLE_BOOTSTRAP_MIR_RETRY", result.stderr)
            self.assertEqual((self.root / "program").read_bytes(), b"keep")
            self.assertEqual(list(work.iterdir()), [work / "trace"])
            return
        progress = re.findall(r"^MIR progress: (\d+/\d+) ", result.stderr, re.MULTILINE)
        self.assertFalse((self.root / "program").exists())
        if mode == "late_duplicate":
            self.assertEqual(result.returncode, 1, self.stderr)
            self.assertIn("cached StepMir1 is registered twice", self.stderr)
            self.assertNotIn(f"{count}/{count}", progress)
            return
        if mode in INVALID_GROUPS or mode in ("member_failed", "first_failed"):
            self.assertGreater(result.returncode, 0)
            self.assertNotEqual(result.returncode, 42)
            self.assertEqual(progress, [])
            if mode == "member_failed":
                # A failed individual nf may keep its .log and .out for inspection.
                for start, _ in self.ranges:
                    self.assertFalse((work / f"Mir{start}").exists())
            else:
                self.assertFalse(list(work.glob("Mir[0-9]*")))
            self.assertFalse(list((work / "src").glob("Mir*.antt")))
            return
        completed = count
        if mode.startswith("pair_") and mode[5:] in INVALID_GROUPS:
            self.assertGreater(result.returncode, 0)
            self.assertNotEqual(result.returncode, 42, self.calls)
            self.assertNotIn(f"{count}/{count}", progress)
            completed = 2
            for i, _ in self.ranges[completed:]:
                self.assertFalse((work / f"Mir{i}").exists())
                self.assertFalse((work / f"src/Mir{i}.antt").exists())
        else:
            # The substitute assembler is the only command that exits 42.
            self.assertEqual(result.returncode, 42, result.stderr)
            self.assertEqual(progress, [f"1/{count}", f"{count}/{count}"])
        self.assertEqual((work / "GroupEnds0").exists(), bool(split))
        for i, end in self.ranges[:completed]:
            crate = "core" if i < 5 else "app"
            term = f"translate_batch Seen_{crate} {i} {end}"
            self.assertEqual((work / f"Mir{i}").read_bytes(), (RECORD + "\n").encode())
            for prefix, value in (("StepMir", term), ("Mir", RECORD)):
                module = work / f"src/{prefix}{i}.antt"
                self.assertEqual(module.read_text().splitlines()[-1], f"value = {value}")

    def assert_group(self, start, stop, crate="core", attempts=1, *, pair=False):
        terms = [f"translate_batch Seen_{crate} {i} {end}" for i, end in self.ranges[start:stop]]
        expected = "value = " + " ∷ ".join(terms + ["[]"])
        name = f"Together{'Pair' if pair else ''}{self.ranges[start][0]}"
        path = self.work / f"{name}.terms"
        self.assertEqual(path.read_text().splitlines(), [expected] * attempts)
        self.assertEqual((self.work / f"src/Step{name}.antt").read_text().splitlines()[-1], expected)

    def test_retry_option_before_cleanup(self):
        for width, retry in ((None, "pairs"), (1, "pairs"), (2, "pairs"), (4, ""),
                             (4, "pair"), (4, "PAIRS"), (4, "single "), (4, "0")):
            with self.subTest(width=width, retry=retry):
                self.drive("invalid", width, mode="bad_option", retry=retry)
        self.drive("single", None, count=2, retry="single")
        self.assertEqual(self.calls, ["Mir0 serial", "Mir1 serial"])

    def test_planners_and_crate_boundaries(self):
        for width, split in ((None, 0), (1, 1), (2, 0), (4, 1)):
            with self.subTest(width=width, split=split):
                self.drive(f"run{width}", width, split=split)
                if width in (None, 1):
                    names = [f"Mir{i}" for i, _ in self.ranges]
                elif width == 2:
                    names = ["Together0", "Together2", "Mir4", "Together5", "Mir11"]
                else:
                    names = ["Together0", "Mir4", "Together5"]
                self.assertEqual(self.calls, [name + " serial" for name in names])
                if width in (2, 4):
                    self.assert_group(0, width)
                    self.assert_group(5, min(8, 5 + width), "app")
                    if width == 2:
                        self.assert_group(2, 4)

    def test_preserve_cached_middle_and_resume(self):
        self.drive("resume", 1, count=5)
        for i in (0, 1, 3, 4):
            (self.work / f"Mir{i}").unlink()
            (self.work / f"src/Mir{i}.antt").unlink()
        # The middle raw result can supply its missing module without an nf call.
        (self.work / "src/Mir2.antt").unlink()
        self.drive("resume", 4, count=5)
        self.assertEqual(self.calls, ["Together0 serial", "Together3 serial"])
        self.assert_group(0, 2)
        self.assert_group(3, 5)
        self.drive("resume", 2, count=5)
        self.assertEqual(self.calls, [])

    def test_invalid_group_never_publishes_a_member(self):
        for mode in INVALID_GROUPS:
            with self.subTest(mode=mode):
                self.drive(mode, 2, count=2, mode=mode)
                self.assertEqual(self.calls, ["Together0 serial"])
                self.assertEqual(self.retries, [])
        for mode in ("step_limit", "similar", "wrong_status"):
            with self.subTest(mode=mode, width=4):
                self.drive("four_" + mode, 4, count=4, mode=mode, retry="pairs")
                self.assertEqual(self.calls, ["Together0 serial"])
                self.assertEqual(self.retries, [])

    def test_process_memory_refusal_retries_members_in_the_same_worker(self):
        for width, count, jobs, retry in ((2, 2, 1, None), (4, 4, 2, None),
                                          (4, 4, 2, "single"), (4, 3, 1, "pairs")):
            with self.subTest(count=count, retry=retry):
                self.drive(f"memory{count}-{retry}", width, count=count, jobs=jobs, mode="memory", retry=retry)
                self.assertEqual(self.retries, [SINGLE_RETRY.format("Together0")])
                self.assert_group(0, count)
                cap = "4GiB" if jobs == 2 else "serial"
                self.assertEqual(self.calls, [f"Together0 {cap}"] + [f"Mir{i} {cap}" for i in range(count)])
                self.assert_refused("Together0")

    def assert_refused(self, name):
        self.assertFalse((self.work / name).exists())
        self.assertFalse((self.work / f"{name}.out").exists())
        self.assertEqual((self.work / f"{name}.log").read_text(), OUT_OF_ROOM + "\n")

    def test_four_way_refusal_tries_pairs_before_individuals(self):
        for mode, names in (
            ("pair_normal", "Together0 TogetherPair0 TogetherPair2"),
            ("pair_memory", "Together0 TogetherPair0 TogetherPair2 Mir2 Mir3"),
            ("memory", "Together0 TogetherPair0 Mir0 Mir1 TogetherPair2 Mir2 Mir3"),
        ):
            with self.subTest(mode=mode):
                self.drive(mode, 4, count=4, jobs=2, mode=mode, retry="pairs")
                self.assertEqual(self.calls, [f"{name} 4GiB" for name in names.split()])
                self.assert_group(0, 4)
                self.assert_refused("Together0")
                messages = [PAIR_RETRY]
                for start in (0, 2):
                    self.assert_group(start, start + 2, pair=True)
                    if f"Mir{start}" in names.split():
                        self.assert_refused(f"TogetherPair{start}")
                        messages.append(SINGLE_RETRY.format(f"TogetherPair{start}"))
                self.assertEqual(self.retries, messages)

    def test_failed_first_pair_cannot_seed_a_restart(self):
        self.drive("first", 4, count=4, mode="first_failed", retry="pairs")
        self.assertEqual(self.calls, ["Together0 serial", "TogetherPair0 serial"])
        self.assertEqual(self.retries, [PAIR_RETRY])
        self.drive("first", 4, count=4, mode="pair_normal", retry="pairs")
        self.assertEqual(self.calls, ["Together0 serial", "TogetherPair0 serial", "TogetherPair2 serial"])
        self.assert_group(0, 2, attempts=2, pair=True)
        self.assertEqual(self.retries, [PAIR_RETRY])

    def test_pair_names_use_first_item_ids_in_each_crate(self):
        self.drive("ids", 4, count=9, mode="pair_normal", retry="pairs")
        self.assertEqual(self.calls, [
            "Together0 serial", "TogetherPair0 serial", "TogetherPair2 serial", "Mir4 serial",
            "Together5 serial", "TogetherPair5 serial", "TogetherPair11 serial",
        ])
        self.assert_group(5, 7, "app", pair=True)
        self.assert_group(7, 9, "app", pair=True)
        self.assertEqual(self.retries, [PAIR_RETRY, PAIR_RETRY.replace("Together0", "Together5")])

    def test_failed_second_pair_keeps_only_the_first(self):
        for mode in ("pair_truncated", "pair_step_limit", "pair_wrong_status", "pair_failed"):
            with self.subTest(mode=mode):
                self.drive(mode, 4, count=4, mode=mode, retry="pairs")
                self.assertEqual(self.calls, ["Together0 serial", "TogetherPair0 serial", "TogetherPair2 serial"])
                self.assertEqual(self.retries, [PAIR_RETRY])
                self.assert_refused("Together0")
                self.assert_group(2, 4, pair=True)
                self.drive(mode, 4, count=4, retry="pairs")
                self.assertEqual(self.calls, ["Together2 serial"])
                self.assertEqual(self.retries, [])
                self.assert_group(2, 4)

    def test_worker_retry_cannot_bypass_a_failed_pair(self):
        self.drive("worker", 4, count=4, jobs=2, mode="pair_failed", retry="pairs")
        self.assertEqual(self.calls, [
            "Together0 4GiB", "TogetherPair0 4GiB", "TogetherPair2 4GiB", "TogetherPair2 serial",
        ])
        self.assertEqual(self.retries, [PAIR_RETRY])
        self.assert_group(2, 4, attempts=2, pair=True)

    def test_failed_individual_after_memory_refusal_is_not_published(self):
        self.drive("member", 2, count=2, mode="member_failed")
        self.assertEqual(self.calls, ["Together0 serial", "Mir0 serial"])

    def test_parallel_retries_are_visible_once_per_refusal_and_do_not_replay(self):
        self.drive("parallel", 2, count=8, jobs=2, mode="memory")
        self.assertCountEqual(self.retries, [
            f"MIR: Together{i} reached the process memory limit, retrying individual batches"
            for i in (0, 2, 5)
        ])
        first = self.stderr
        self.drive("parallel", 2, count=8, jobs=2, mode="memory")
        self.assertEqual(self.calls, [])
        self.assertEqual(self.retries, [])

        # The real progress pipe supplies the evidence parser on both attempts.
        log = self.root / "build.log"
        log.write_text(f"Stage 0\nStage 1\n{first}Stage 1\n{self.stderr}")
        result = subprocess.run(
            [sys.executable, "-B", "-m", "app.bootstrap_evidence", str(log), str(self.root),
             "--stage1-restarts", "1", "--memory-events", "--exit-code", "42"],
            cwd=RATTLE.parent, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["mir_batches"], 8)
        self.assertEqual(report["memory_events"]["mir_groups"], 3)

    def test_repeat_refusal_counts_each_attempt_even_when_a_member_fails(self):
        self.drive("failed_retry", 2, count=2, jobs=2, mode="member_failed")
        self.assertEqual(self.calls, [
            "Together0 4GiB", "Mir0 4GiB", "Together0 serial", "Mir0 serial"
        ])
        self.assertEqual(self.retries, [
            "MIR: Together0 reached the process memory limit, retrying individual batches"
        ] * 2)

    def test_duplicate_during_dispatch_stops_before_final_progress(self):
        self.drive("duplicate", 1, count=2, mode="late_duplicate")

    def test_retry_after_result_rename_before_index_append(self):
        # Fail only the first attempt to look up the final result. Its
        # raw evaluation and both modules are already in place on retry.
        grep = self.root / "grep"
        grep.write_text(r"""#!/bin/bash
set -eu
if [[ $1 = -Fxc && $2 = 'pub mod Mir1' && -n ${room:-} && ! -e injected ]]; then
    test -s src/Mir1.antt
    touch injected
    exit 17
fi
exec /usr/bin/grep "$@"
""")
        grep.chmod(0o755)
        for width in (1, 2):
            with self.subTest(width=width):
                name = f"index{width}"
                self.drive(name, width, count=2, jobs=2)
                self.assertTrue((self.work / "injected").exists())
                expected = ["Mir0 4GiB", "Mir1 4GiB"] if width == 1 else ["Together0 4GiB"]
                self.assertCountEqual(self.calls, expected)
                index = self.work / "src/Lib.antt"
                entries = index.read_text().splitlines()
                for key in ("StepMir0", "StepMir1", "Mir0", "Mir1"):
                    self.assertEqual(entries.count("pub mod " + key), 1, key)
                self.drive(name, width, count=2, jobs=2)
                self.assertEqual(self.calls, [])
                self.assertEqual(index.read_text().splitlines(), entries)

    def test_retry_after_failed_module_render(self):
        self.drive("clean", 2, count=2)
        clean = self.work
        sed = self.root / "sed"
        sed.write_text(r"""#!/bin/bash
set -eu
if [[ $1 = 's/ {s = [^{}]*}//g' && $2 = Mir1 ]]; then
    echo "${room:-serial}" >> strips
    if [[ ! -e injected ]]; then
        touch injected
        echo bogus
        exit 17
    fi
fi
exec /usr/bin/sed "$@"
""")
        sed.chmod(0o755)
        self.drive("strip", 2, count=2, jobs=2)
        self.assertEqual(self.calls, ["Together0 4GiB"])
        self.assertEqual((self.work / "strips").read_text().splitlines(), ["4GiB", "serial"])
        for i in (0, 1):
            for name in (f"Mir{i}", f"src/StepMir{i}.antt", f"src/Mir{i}.antt"):
                self.assertEqual((self.work / name).read_bytes(), (clean / name).read_bytes())

    def test_retry_whole_group(self):
        self.drive("retry", 2, count=2, jobs=2, mode="retry")
        self.assertEqual(self.calls, ["Together0 4GiB", "Together0 serial"])
        self.assert_group(0, 2, attempts=2)


if __name__ == "__main__":
    unittest.main()
