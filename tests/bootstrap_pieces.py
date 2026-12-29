"""Run the Linux assembly driver with a stand-in for AnTT, without checking a proof."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

BOOTSTRAP = Path(__file__).resolve().parents[1] / "rattle/bootstrap"
LIMITS = "--step-limit 400000000000 --memory-limit 256GiB"
WORDS = ((1, 2), (), (0,), (2**64 - 1,), (0x0102030405060708,), (6,), (), (8,), (9,), (10,), (11,))
REFUSAL = ("antt: out of room: this process holds {0} MiB of memory, over its limit of {0} MiB "
           "(--process-memory SIZE; by default nine tenths of the machine's memory, or of the container's).")
RETRY = "assembly: PieceGroup{} reached the process memory limit, retrying individual pieces"
ANTT = r"""#!/bin/bash
set -eu
printf '%s\n' "$*" >> trace
if [[ -v RATTLE_REFERENCE_ANTT_MIB ]]; then
  [[ $* == *" -j 1" && $* == *" --process-memory 2304MiB "* ]]
  set -- "${@:1:$#-2}"
  # The worker appends the cap when the caller supplied none.
  if [[ ${@: -2:1} == --process-memory ]]; then set -- "${@:1:$#-2}"; fi
fi
if [[ $1 = check ]]; then exit 0; fi
[[ $1 = nf && ${!#} = value ]]
module=${@: -2:1}
name=${module#src/Step}
name=${name%.antt}
if [[ -v FORBID_PIECES && $name == Piece* ]]; then exit 17; fi
if [[ $name == PieceGroup* || ( $name == Piece* && ${RATTLE_BOOTSTRAP_PIECE_GROUP:-} == auto ) ]]; then
  # Make overlapping invocations observable even if a retry succeeds.
  mkdir busy || { touch overlap; exit 17; }
  trap 'rmdir busy' EXIT
  sleep 0.03
fi
case "$name" in
  SurveyRuntime) echo '"code 1 8 8 0 main"' ;;
  SurveyMain) echo '[]' ;;
  Count) printf '%s\n' "$COUNT" ;;
  Piece*) cat "answers/$name" ;;
  *) exit 2 ;;
esac
if [[ " $REFUSE " == *" $name "* ]]; then echo "$MONITOR" >&2; exit "$REFUSAL_STATUS"; fi
if [[ $name = "$FAIL" ]]; then echo 'normalization stopped' >&2; exit 3; fi
"""


def piece(words):
    if not words:
        return "some []"
    return "some (" + "".join(f"{word} ∷ " for word in words) + "[])"


def group(items):
    return "".join(f"{item} ∷ " for item in items) + "[]\n"


class BootstrapPieces(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.output = self.work / "program"
        self.trace = self.work / "trace"
        self.answers = self.work / "answers"
        self.answers.mkdir()
        (self.work / "src").mkdir()
        (self.work / "src/Lib.antt").write_text("pub mod Whole\n")
        driver = self.work / "bootstrap"
        driver.mkdir()
        for name in ("assemble.sh", "modules.sh", "assembly-limits.sh", "imports", "Compiled.antt",
                     "piece-groups.sh"):
            if name == "piece-groups.sh" and not (BOOTSTRAP / name).exists():
                continue
            shutil.copyfile(BOOTSTRAP / name, driver / name)
        self.antt = self.work / "antt"
        self.antt.write_text(ANTT)
        self.antt.chmod(0o755)
        for index, words in enumerate(WORDS):
            (self.answers / f"Piece{index}").write_text(piece(words) + "\n", encoding="utf-8")

    def assemble(self, size, count, memory=None, *, jobs=1, bad=None, fail="", invalid_count=None,
                 grep_fault=None, bad_start=4, refuse="", refusal_status=3, worker=False):
        env = {"PATH": os.environ["PATH"], "ANTT": str(self.antt), "COUNT": str(count),
               "JOBS": str(jobs), "FAIL": fail, "REFUSE": refuse, "REFUSAL_STATUS": str(refusal_status),
               "MONITOR": REFUSAL.format((memory or 4) * 1024)}
        if worker:
            wrapper = self.work / "bootstrap/antt-worker.sh"
            shutil.copyfile(BOOTSTRAP / "antt-worker.sh", wrapper)
            wrapper.chmod(0o755)
            env.update(ANTT=str(wrapper), RATTLE_REFERENCE_CHECKER=str(self.antt),
                       RATTLE_REFERENCE_ANTT_MIB="2304", MONITOR=REFUSAL.format(2304))
        if grep_fault:
            env.update(PATH=f"{self.work}:{env['PATH']}", FAULT=grep_fault)
        if invalid_count is not None:
            env.update(COUNT=invalid_count, FORBID_PIECES="1", PATH=f"{self.work}:{env['PATH']}")
        if size is not None:
            env["RATTLE_BOOTSTRAP_PIECE_GROUP"] = str(size)
        if memory is not None:
            env["JOB_MEMORY"] = str(memory)
        width = 4 if size == "auto" else size
        if width in (2, 4):
            for start in range(0, count, width):
                contents = group(map(piece, WORDS[start:min(start + width, count)]))
                if bad is not None and start == bad_start:
                    contents = bad
                (self.answers / f"PieceGroup{start}").write_text(contents, encoding="utf-8")
        self.trace.write_text("")
        return subprocess.run(["bash", "bootstrap/assemble.sh", self.output.name],
                              cwd=self.work, env=env, capture_output=True, text=True, timeout=15)

    def test_order_limits_and_executable(self):
        for size, count, memory, jobs in (
            (None, 5, None, 1), (1, 5, None, 1), (2, 5, 2, 4), (4, 5, None, 4),
            (4, 4, None, 1), (4, 1, None, 1), (2, 11, None, 4), ("auto", 5, None, 4),
        ):
            with self.subTest(size=size, count=count, memory=memory, jobs=jobs):
                result = self.assemble(size, count, memory, jobs=jobs)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse((self.work / "overlap").exists())
                expected = [f"check {LIMITS} src/{name}.antt" for name in ("Target", "Compiled")]
                expected.append(f"nf --whole {LIMITS} src/StepCount.antt value")
                terms = {}
                width = 4 if size == "auto" else size or 1
                for start in range(0, count, width):
                    name = f"Piece{start}"
                    term = f"piece Whole Statics Layout {start}"
                    cap = ""
                    if width > 1:
                        name = f"PieceGroup{start}"
                        term = group(f"piece Whole Statics Layout {i}"
                                     for i in range(start, min(start + width, count))).rstrip("\n")
                        cap = f" --process-memory {memory or 4}GiB"
                    module = f"src/Step{name}.antt"
                    expected.append(f"nf --whole {LIMITS}{cap} {module} value")
                    terms[module] = term
                calls = [line for line in self.trace.read_text().splitlines() if "StepSurvey" not in line]
                self.assertEqual(calls, expected)
                for module, term in terms.items():
                    source = (self.work / module).read_text(encoding="utf-8")
                    self.assertEqual(source.splitlines()[-1], f"value = {term}")
                for i in range(count):
                    self.assertEqual((self.work / f"Piece{i}").read_bytes(),
                                     (self.answers / f"Piece{i}").read_bytes())
                executable = b"".join(n.to_bytes(8, "little") for words in WORDS[:count] for n in words)
                self.assertEqual(self.output.read_bytes(), executable)
                self.assertTrue(os.access(self.output, os.X_OK))

    def assert_piece_calls(self, names, cap="4GiB", suffix=""):
        calls = [s for s in self.trace.read_text().splitlines() if "src/StepPiece" in s]
        self.assertEqual(calls, [
            f"nf --whole {LIMITS} --process-memory {cap} src/Step{name}.antt value{suffix}" for name in names
        ])
        registered = (self.work / "src/Lib.antt").read_text().splitlines()
        self.assertCountEqual([s for s in registered if s.startswith("pub mod StepPiece")],
                              [f"pub mod Step{name}" for name in names])
        self.assertFalse((self.work / "overlap").exists())
        for name in names:
            if not name.startswith("PieceGroup"):
                term = (self.work / f"src/Step{name}.antt").read_text(encoding="utf-8").splitlines()[-1]
                self.assertEqual(term, f"value = piece Whole Statics Layout {name[5:]}")

    def assert_recovery(self, result, starts, mib, count):
        messages = [s for s in result.stderr.splitlines() if s.startswith("assembly: PieceGroup")]
        self.assertEqual(messages, [RETRY.format(i) for i in starts])
        self.assertNotIn("retrying", result.stdout)
        for start in starts:
            name = f"PieceGroup{start}"
            self.assertEqual((self.work / f"{name}.log").read_text(), REFUSAL.format(mib) + "\n")
            self.assertFalse((self.work / f"{name}.out").exists())
            self.assertFalse((self.work / name).exists())
        for i in range(count):
            self.assertEqual((self.work / f"Piece{i}").read_bytes(), (self.answers / f"Piece{i}").read_bytes())
        data = b"".join(n.to_bytes(8, "little") for words in WORDS[:count] for n in words)
        self.assertEqual(self.output.read_bytes(), data)
        self.assertTrue(os.access(self.output, os.X_OK))

    def test_auto_retries_only_the_refused_group(self):
        for start, memory in ((0, 4), (4, 2), (8, 4)):
            with self.subTest(start=start):
                name = f"PieceGroup{start}"
                # Never use this plausible but incomplete prefix as a piece.
                result = self.assemble("auto", 9, memory, jobs=4, refuse=name,
                                       bad="some (999 ∷ []) ∷ ", bad_start=start)
                self.assertEqual(result.returncode, 0, result.stderr)
                expected = ["PieceGroup0", "PieceGroup4", "PieceGroup8"]
                pos = expected.index(name) + 1
                expected[pos:pos] = [f"Piece{i}" for i in range(start, min(start + 4, 9))]
                self.assert_piece_calls(expected, f"{memory}GiB")
                self.assert_recovery(result, [start], memory * 1024, 9)

    def test_auto_worker_retries_twice_including_three_piece_tail(self):
        args = dict(size="auto", count=11, memory=4, jobs=2, worker=True)
        groups = ["PieceGroup0", "Piece0", "Piece1", "Piece2", "Piece3", "PieceGroup4", "PieceGroup8"]
        result = self.assemble(**args, refuse="PieceGroup0 PieceGroup8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_piece_calls(groups + ["Piece8", "Piece9", "Piece10"], "2304MiB", " -j 1")
        self.assert_recovery(result, [0, 8], 2304, 11)
        first = result.stderr

        # Neither the old tail log nor the current first group permits another retry.
        result = self.assemble(**args, refuse="PieceGroup0", fail="PieceGroup8")
        self.assertNotEqual(result.returncode, 0)
        self.assert_piece_calls(groups, "2304MiB", " -j 1")
        self.assertIn("normalization stopped", result.stderr)
        self.assertEqual([s for s in result.stderr.splitlines() if "retrying" in s], [RETRY.format(0)])
        self.assertFalse(self.output.exists())

        # Only the driver prefix is synthetic. Preserve both assembly logs,
        # including the failed run's unrelated error in the last group.
        log = self.work / "build.log"
        plan = "Stage 1\nsyntax: 1 batches\nnames: example\nMIR: 1 batches\n"
        start = "Stage 0\n" + plan + first
        for data, flags, count in (
            (first, [], 0),
            (start, [], 2),
            (start + plan + result.stderr, ["--stage1-restarts", "1"], 3),
        ):
            log.write_text(data, encoding="utf-8")
            report = subprocess.run(
                [sys.executable, "-B", "-m", "app.bootstrap_evidence", str(log),
                 str(self.work / "build"), "--piece-events", *flags],
                cwd=BOOTSTRAP.parents[1], capture_output=True, text=True, timeout=15,
            )
            self.assertEqual(report.returncode, 2, report.stderr)
            body = json.loads(report.stdout)
            self.assertEqual((body["schema"], body["status"]), (4, "incomplete"))
            self.assertEqual(body["memory_events"]["piece_groups"], count)

    def test_no_retry_on_other_errors_or_in_numeric_modes(self):
        for size, options in (
            ("auto", {"fail": "PieceGroup0"}),
            ("auto", {"refuse": "PieceGroup0", "refusal_status": 17}),
            ("auto", {"bad": "none ∷ []\n", "bad_start": 0}),
            ("auto", {"bad": "none ∷ []\n", "bad_start": 0, "refuse": "PieceGroup0", "refusal_status": 0}),
            (2, {"refuse": "PieceGroup0"}), (4, {"refuse": "PieceGroup0"}),
        ):
            with self.subTest(size=size, options=options):
                self.output.write_bytes(b"old")
                result = self.assemble(size, 5, **options)
                self.assertNotEqual(result.returncode, 0)
                self.assert_piece_calls(["PieceGroup0"])
                self.assertNotIn("retrying", result.stderr)
                self.assertFalse(self.output.exists())
                if "refuse" in options and options.get("refusal_status") != 0:
                    self.assertIn(REFUSAL.format(4096), result.stderr)
                if "fail" in options:
                    self.assertIn("normalization stopped", result.stderr)

    def test_auto_stops_at_failed_individual(self):
        for failure in ("memory", "malformed"):
            with self.subTest(failure=failure):
                refuse = "PieceGroup0"
                if failure == "memory":
                    refuse += " Piece1"
                else:
                    (self.answers / "Piece1").write_bytes(b"none\n")
                self.output.write_bytes(b"old")
                result = self.assemble("auto", 5, jobs=4, refuse=refuse)
                self.assertNotEqual(result.returncode, 0)
                self.assert_piece_calls(["PieceGroup0", "Piece0", "Piece1"])
                self.assertEqual(result.stderr.splitlines().count(RETRY.format(0)), 1)
                self.assertFalse(self.output.exists())
                if failure == "memory":
                    self.assertIn(REFUSAL.format(4096), result.stderr)
                    self.assertFalse((self.work / "Piece1").exists())

    def test_registry_read_error_stops_before_proof_check(self):
        grep = self.work / "grep"
        grep.write_text(r"""#!/bin/bash
if [[ ${!#} == src/Lib.antt ]]; then
  for arg in "$@"; do
    if [[ $arg == "pub mod $FAULT" ]]; then
      /usr/bin/grep "$@"
      echo "$FAULT" >> injected
      exit 2
    fi
  done
fi
exec /usr/bin/grep "$@"
""")
        grep.chmod(0o755)
        registry = self.work / "src/Lib.antt"
        for name in ("Target", "Compiled"):
            with self.subTest(name=name):
                self.assertEqual(self.assemble(None, 1).returncode, 0)
                original = self.output.read_bytes()
                injected = self.work / "injected"
                injected.write_text("")
                result = self.assemble(None, 1, grep_fault=name)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(injected.read_text(), name + "\n")
                self.assertFalse(self.output.exists())
                lines = registry.read_text().splitlines()
                self.assertEqual(lines.count("pub mod Target"), 1)
                self.assertNotIn("pub mod Compiled", lines)
                calls = [s for s in self.trace.read_text().splitlines() if "StepSurvey" not in s]
                self.assertEqual(calls, [] if name == "Target" else [f"check {LIMITS} src/Target.antt"])
                self.assertEqual(self.assemble(None, 1).returncode, 0)
                self.assertEqual(self.output.read_bytes(), original)
                lines = registry.read_text().splitlines()
                for entry in ("Target", "Compiled"):
                    self.assertEqual(lines.count(f"pub mod {entry}"), 1)

        # A registration failure cannot be treated as a checker refusal.
        result = self.assemble("auto", 5, grep_fault="StepPieceGroup0", refuse="PieceGroup0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("StepPieceGroup0", result.stderr)
        self.assertNotIn("retrying", result.stderr)
        self.assert_piece_calls([])
        self.assertFalse(self.output.exists())

    def test_reject_count_before_scheduling(self):
        # The original scheduler buffers all of seq before starting AnTT.
        # Never let an overflowing count reach a real sequence generator.
        seq = self.work / "seq"
        seq.write_text("#!/bin/bash\necho 'unexpected seq' >> trace\nexit 17\n")
        seq.chmod(0o755)
        for size in (None, 4):
            for value in ("0", "01", "9223372036854775808", "1\n2", "1\n", "", "2 ", "x"):
                with self.subTest(size=size, count=value):
                    self.output.write_bytes(b"old executable")
                    result = self.assemble(size, 0, invalid_count=value)
                    calls = self.trace.read_text()
                    self.assertIn("src/StepCount.antt value", calls)
                    self.assertNotIn("unexpected seq", calls)
                    self.assertNotIn("src/StepPiece", calls)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(os.path.lexists(self.output))

    def one_piece(self, size, answer):
        self.output.write_bytes(b"old executable")
        (self.answers / "Piece0").write_bytes(answer.encode())
        result = self.assemble(size, 1, bad=answer, bad_start=0)
        name = "Piece0" if size is None else "PieceGroup0"
        self.assertIn(f"src/Step{name}.antt value", self.trace.read_text())
        return result

    def test_decimal_words_in_both_decoders(self):
        words = (0, 10, 2**63, 2**64 - 1)
        expected = b"".join(n.to_bytes(8, "little") for n in words)
        for size, answer in ((None, piece(words) + "\n"), (2, group([piece(words)]))):
            with self.subTest(size=size):
                result = self.one_piece(size, answer)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.output.read_bytes(), expected)

    def test_reject_malformed_words_in_both_decoders(self):
        valid = piece([10])
        for size in (None, 2):
            def render(value):
                return value + "\n" if size is None else group([value])

            line = render(valid)
            for label, answer in (
                ("octal", render(piece(["010"]))),
                ("unclosed", render(valid[:-1])),
                ("no final LF", line[:-1]),
                ("NUL instead of LF", line[:-1] + "\0"),
                ("second line", line + line),
                ("unfinished tail", line + "some ("),
                ("embedded NUL", render(valid + "\0junk")),
                ("overflow", render(piece([2**64]))),
            ):
                with self.subTest(size=size, case=label):
                    result = self.one_piece(size, answer)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(os.path.lexists(self.output))

    def test_later_piece_cannot_mask_a_failed_decode(self):
        grep = self.work / "grep"
        grep.write_text(r"""#!/bin/bash
if [[ ${!#} = Piece1 && ${2:-} = '[0-9]+' ]]; then
    /usr/bin/grep "$@"
    touch injected
    exit 2
fi
exec /usr/bin/grep "$@"
""")
        grep.chmod(0o755)
        injected = self.work / "injected"
        for size in (None, 2):
            for fault in ("overflow", "read"):
                with self.subTest(size=size, fault=fault):
                    injected.unlink(missing_ok=True)
                    words = (WORDS[0], (2**64 if fault == "overflow" else 10,), WORDS[2])
                    (self.answers / "Piece1").write_text(piece(words[1]) + "\n")
                    self.output.write_bytes(b"old executable")
                    result = self.assemble(size, 3, bad=group(map(piece, words[:2])), bad_start=0,
                                           grep_fault="decode" if fault == "read" else None)
                    self.assertEqual(injected.exists(), fault == "read")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(os.path.lexists(self.output))

    def test_reject_invalid_second_group(self):
        a, b, c, d = map(piece, WORDS[4:8])
        valid = group((a, b, c, d))
        cases = {
            "none": group((a, "none", c, d)),
            "bad word": group((a, "some (-1 ∷ [])", c, d)),
            "overflow": group((a, piece([2**64]), c, d)),
            "leading zero": group((a, "some (06 ∷ [])", c, d)),
            "missing": group((a, b, c)),
            "extra": group((a, b, c, d, "some []")),
            "truncated": valid[:-3],
            "no final newline": valid[:-1],
            "extra line": valid + "\n",
            "embedded newline": valid.replace(" ∷ some", "\nsome", 1),
            "trailing text": valid[:-1] + " junk\n",
            "empty": "",
            "nonzero after valid output": valid,
        }
        for label, response in cases.items():
            with self.subTest(case=label):
                # Neither an old group nor individually cached words may rescue a bad run.
                self.output.write_bytes(b"old executable")
                (self.work / "PieceGroup4").write_text(valid, encoding="utf-8")
                (self.work / "Piece4").write_bytes((self.answers / "Piece4").read_bytes())
                fail = "PieceGroup4" if response == valid else ""
                result = self.assemble(4, 8, bad=response, fail=fail)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("src/StepPieceGroup4.antt value", self.trace.read_text())
                self.assertFalse(os.path.lexists(self.output))
                if fail:
                    self.assertIn("normalization stopped", result.stderr)


if __name__ == "__main__":
    unittest.main()
