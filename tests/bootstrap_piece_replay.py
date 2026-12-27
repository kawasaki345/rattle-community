"""Exercise the Linux piece replay with a stand-in for the retained checker."""
from itertools import product
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().with_name("bootstrap_piece_replay.sh")
PIECES = ("some (1 ∷ 2 ∷ [])", "some []", "some (0 ∷ [])",
          "some (18446744073709551615 ∷ [])", "some (5 ∷ [])")
START = ["Target", "Compiled", "StepCount"]
ANTT = r"""#!/bin/bash
set -euo pipefail
action=$1
shift
[[ ${@: -2:1} == -j && ${!#} == 1 && $JOBS == 1 ]]
step=0 memory=0 cap=0 whole=0 value=0 module=
while (($#)); do
  case $1 in
    --step-limit) [[ $step == 0 && $2 == 400000000000 ]]; step=1; shift ;;
    --memory-limit) [[ $memory == 0 && $2 == 256GiB ]]; memory=1; shift ;;
    --process-memory) [[ $cap == 0 && $2 == 4GiB ]]; cap=1; shift ;;
    -j) [[ $# == 2 ]]; shift ;;
    --whole) [[ $whole == 0 ]]; whole=1 ;;
    value) [[ $value == 0 ]]; value=1 ;;
    src/*.antt) [[ -z $module ]]; module=$1 ;;
    *) exit 17 ;;
  esac
  shift
done
[[ $step$memory$cap == 111 && -s $module ]]
name=${module#src/}
name=${name%.antt}
echo "$name" >> "$FIXTURE/calls"
stage=$RATTLE_ROOT/build/stage1
[[ $PWD == "$TMPDIR/"* && $ANTT_CACHE_DIR == "$TMPDIR/"* ]]
[[ $PWD != "$stage"* && $ANTT_CACHE_DIR != "$stage"* ]]
cmp antt-project.json "$stage/bootstrap.work/antt-project.json"
# Mutate both copies so a hard link would be observable in the original tree.
seed=$ANTT_CACHE_DIR/seed
if [[ $name == Target ]]; then
  [[ $(< "$seed") == warm && ! -e Count && ! -e Piece0 && ! -e PieceGroup0 ]]
  echo used > "$seed"
  echo >> src/Target.antt
else
  [[ $(< "$seed") == used ]]
fi
case $name in
  Target|Compiled) [[ $action == check && $whole$value == 00 ]] ;;
  StepCount|StepPieceGroup*)
    [[ $action == nf && $whole$value == 11 ]]
    tail -n 1 "$module" | cmp - "$FIXTURE/$name.term"
    cat "$FIXTURE/$name.answer" ;;
  *) exit 17 ;;
esac
if [[ $name == "$FAIL" ]]; then echo "failed $name" >&2; exit 3; fi
"""


@unittest.skipUnless(sys.platform == "linux", "requires Linux shell tools")
class PieceReplay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="piece replay ")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.scratch = self.base / "scratch"
        self.scratch.mkdir()
        self.root = self.base / "retained"
        self.stage = self.root / "build/stage1"
        self.work = self.stage / "bootstrap.work"
        (self.work / "src").mkdir(parents=True)
        (self.work / "antt-project.json").write_text('{"name":"Build","src":"src"}\n')
        (self.work / "src/Lib.antt").write_text("pub mod Target\npub mod Compiled\n")
        for name in ("Target", "Compiled"):
            (self.work / f"src/{name}.antt").write_text(f"-- {name}\n")
        (self.work / "Count").write_text("5\n")
        for i, piece in enumerate(PIECES):
            (self.work / f"Piece{i}").write_text(piece + "\n", encoding="utf-8")
        (self.work / "PieceGroup0").write_text("stale\n")
        (self.stage / "antt-cache").mkdir()
        (self.stage / "antt-cache/seed").write_text("warm\n")
        checker = self.root / "build/cargo/release/antt"
        checker.parent.mkdir(parents=True)
        checker.write_text(ANTT)
        checker.chmod(0o755)
        self.calls = self.base / "calls"
        (self.base / "StepCount.term").write_text("value = piece_count Layout\n")
        (self.base / "StepCount.answer").write_text("5\n")

    def groups(self, width):
        for start in range(0, len(PIECES), width):
            name = f"StepPieceGroup{start}"
            members = PIECES[start:start + width]
            terms = "".join(f"piece Whole Statics Layout {start + offset} ∷ "
                            for offset in range(len(members)))
            (self.base / f"{name}.term").write_text(f"value = {terms}[]\n", encoding="utf-8")
            answer = "".join(f"{piece} ∷ " for piece in members) + "[]\n"
            (self.base / f"{name}.answer").write_text(answer, encoding="utf-8")

    def snapshot(self):
        return {path: path.readlink() if path.is_symlink() else path.read_bytes() if path.is_file() else None
                for path in self.root.rglob("*")}

    def replay(self, *args, fail="", temp=None):
        before = self.snapshot()
        self.calls.write_text("")
        env = dict(PATH=os.environ["PATH"], FIXTURE=str(self.base), FAIL=fail,
                   RATTLE_ROOT=str(self.root), TMPDIR=str(temp or self.scratch), JOBS="8",
                   ANTT="/bin/false", TIME="/bin/false", room="128MiB", JOB_MEMORY="8",
                   RATTLE_BOOTSTRAP_SURVEY_BATCH="0", ANTT_CACHE_DIR=str(self.base / "outside"))
        result = subprocess.run(["bash", SCRIPT, *args], env=env, cwd=self.base,
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(list(self.scratch.iterdir()), [])
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.base / "outside").exists())
        if result.returncode:
            self.assertNotIn("MATCH", result.stdout + result.stderr)
        return result, self.calls.read_text().splitlines()

    def test_prefix_and_full(self):
        for mode, width in product(("--first-group", "--all"), (2, 4)):
            with self.subTest(mode=mode, width=width):
                self.groups(width)
                result, calls = self.replay(mode, str(width))
                self.assertEqual(result.returncode, 0, result.stderr)
                count = width if mode == "--first-group" else len(PIECES)
                expected = START + [f"StepPieceGroup{i}" for i in range(0, count, width)]
                self.assertEqual(calls, expected)
                header, *rows, final = result.stdout.splitlines()
                self.assertEqual(header, "module\tstatus\tmax_rss_kib\tseconds")
                self.assertEqual(final, f"MATCH {mode[2:]} {count}/{len(PIECES)}")
                for name, row in zip(expected, rows, strict=True):
                    module, status, rss, seconds = row.split("\t")
                    self.assertEqual((module, status), (f"src/{name}.antt", "0"))
                    self.assertGreater(int(rss), 0)
                    self.assertGreaterEqual(float(seconds), 0)

    def test_usage(self):
        for args in ((), ("--all",), ("4",), ("--all", "1"), ("--all", "04"), ("--first-group", "3"),
                     ("--first", "4"), ("4", "--all"), ("--all", "4", "extra")):
            with self.subTest(args=args):
                result, calls = self.replay(*args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(calls, [])

    def test_temp_inside_stage(self):
        self.groups(4)
        alias = self.base / "temp alias"
        alias.symlink_to(self.work)
        for temp in (self.stage, self.work, alias):
            with self.subTest(temp=temp):
                result, calls = self.replay("--all", "4", temp=temp)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(calls, [])

    def test_reject_linked_inputs(self):
        self.groups(4)
        # Each link resolves to the original valid bytes, so only the path differs.
        for path in (self.work, self.work / "src", self.work / "src/Target.antt",
                     self.work / "antt-project.json", self.stage / "antt-cache",
                     self.stage / "antt-cache/seed", self.work / "Count", self.work / "Piece0"):
            with self.subTest(path=path):
                target = self.base / "link target"
                path.rename(target)
                path.symlink_to(target)
                try:
                    result, calls = self.replay("--all", "4")
                    self.assertNotEqual(result.returncode, 0)
                    if path.name not in ("Count", "Piece0"):
                        self.assertEqual(calls, [])
                finally:
                    path.unlink()
                    target.rename(path)

    def test_failed_child_even_with_complete_output(self):
        self.groups(4)
        sequence = START + ["StepPieceGroup0", "StepPieceGroup4"]
        for index, name in enumerate(sequence):
            with self.subTest(name=name):
                result, calls = self.replay("--all", "4", fail=name)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(calls, sequence[:index + 1])
                self.assertIn(f"src/{name}.antt\t3\t", result.stderr)

    def test_invalid_or_different_output(self):
        for name, answer in (("StepCount", "4\n"), ("StepCount", "0\n"),
                             ("StepPieceGroup0", "none ∷ some [] ∷ []\n"),
                             ("StepPieceGroup0", "some (2 ∷ 1 ∷ []) ∷ some [] ∷ []\n"),
                             ("StepPieceGroup4", "some (6 ∷ []) ∷ []\n"),
                             ("StepPieceGroup4", "some (5 ∷ []) ∷ []")):
            with self.subTest(name=name, answer=answer):
                self.groups(2)
                (self.base / "StepCount.answer").write_text("5\n")
                (self.base / f"{name}.answer").write_text(answer, encoding="utf-8")
                result, calls = self.replay("--all", "2")
                self.assertIn(name, calls)
                self.assertNotEqual(result.returncode, 0)

    def test_prefix_includes_zero_and_excludes_tail(self):
        self.groups(4)
        (self.work / "Piece4").write_bytes(b"some []\n")
        result, _ = self.replay("--first-group", "4")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines()[-1], "MATCH first-group 4/5")
        (self.work / "Piece0").write_bytes(b"some []\n")
        result, _ = self.replay("--first-group", "4")
        self.assertNotEqual(result.returncode, 0)

    def test_damaged_saved_piece(self):
        self.groups(4)
        saved = self.work / "Piece4"
        for data in (b"some []\n", saved.read_bytes()[:-1], None):
            with self.subTest(data=data):
                if data is None:
                    saved.unlink()
                else:
                    saved.write_bytes(data)
                result, _ = self.replay("--all", "4")
                self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
