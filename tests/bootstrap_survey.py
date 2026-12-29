"""Exercise Linux assembly survey failures with a stand-in for AnTT."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


BOOTSTRAP = Path(__file__).resolve().parents[1] / "rattle/bootstrap"
ANTT = r"""#!/bin/bash
set -eu
printf '%s\n' "$*" >> trace
if [[ $1 = check ]]; then exit 0; fi
[[ $1 = nf && ${!#} = value ]]
if [[ $TARGET = graph && ${@: -2:1} = src/StepSurvey* ]]; then
  case "${@: -2:1}" in
    src/StepSurveyRuntime.antt) echo '"code 1 8 8 0 runtime;needs root"' ;;
    src/StepSurveyMain.antt)
      printf '"code 2 8 8 0 main;needs root'
      printf ';needs seed%d' {138..100}
      echo '"' ;;
    src/StepSurvey_1000_aa.antt) echo '"code 3 8 8 0 root;needs common;needs alpha"' ;;
    src/StepSurvey_1000_ab.antt) echo '"data 4 8 8 0 static_item 12;needs beta;needs common"' ;;
    src/StepSurvey_1001_aa.antt)
      if [[ ${LOSE:-0} = 1 ]]; then mv Survey_1000_aa.lines saved; fi
      echo '"code 5 8 8 0 common;needs root;needs empty;needs static_item 12"' ;;
    src/StepSurvey_1002_aa.antt) echo '[]' ;;
    *) exit 19 ;;
  esac
  exit 0
fi
case "${@: -2:1}" in
  src/StepSurveyRuntime.antt)
    if [[ $EMPTY = SurveyRuntime ]]; then echo '[]'; else echo '"code 1 8 8 0 runtime"'; fi ;;
  src/StepSurveyMain.antt)
    if [[ $TARGET = batches ]]; then
      [[ $BATCH == 23 && $BATCH_BYTES == 400 ]]
      printf '"code 2 8 8 0 main;needs req100'
      for ((i=100; i < 100+REQUESTS; i++)); do printf ';needs req%d' "$i"; done
      echo '"'
      exit 0
    fi
    case "$TARGET" in
      stubs) echo '"stub 2 8 8 0 function_item (callee 7 C.no_args)"'; exit 0 ;;
      missing) echo '"missing 2 8 8 0 static_item 17"'; exit 0 ;;
      duplicate) echo '"code 9007199254740993 8 8 0 first;code 9007199254740993 8 8 0 second"'; exit 0 ;;
      statics)
        # Distinct hashes that would coincide if compared as doubles.
        echo '"data 9007199254740992 8 8 0 static_item 12;data 9007199254740993 8 8 0 static_item 15;data 20 8 8 0 static_item 2001"'
        exit 0 ;;
    esac
    case "$EMPTY" in
      SurveyMain) echo '[]' ;;
      SurveyRuntime) echo '"code 2 8 8 0 main"' ;;
      *) echo '"code 2 8 8 0 main;needs beta;needs alpha"' ;;
    esac ;;
  src/StepSurvey_1000_*.antt)
    module=${@: -2:1}
    if [[ $TARGET != batches ]]; then
      [[ $module == src/StepSurvey_1000_aa.antt ]]
      echo '"code 3 8 8 0 alpha;code 4 8 8 0 beta"'
      exit 0
    fi
    term=$(tail -n 1 "$module")
    echo "$term" >> "$module.calls"
    if [[ $module == *_ab.antt && ${RETRY:-0} == 1 && ! -e retried ]]; then
      touch retried
      echo '"code 999 8 8 0 partial"'
      exit 3
    fi
    # The first layout batch hits the byte limit, later ones hit the item cap.
    read -ra parts <<< "${term//,/ }"
    for request in "${parts[@]}"; do
      [[ $request == req* ]] || continue
      size=8
      if [[ $request == req100 ]]; then size=128; fi
      printf '"code %s %s 8 0 %s;"\n' "${request#req}" "$size" "$request"
    done ;;
  src/StepCount.antt) echo 1 ;;
  src/StepPiece0.antt) echo 'some (7 ∷ [])' ;;
  *) exit 17 ;;
esac
"""

# Intercept just the survey operation, not module generation or piece validation.
FAULT = r"""#!/bin/bash
set -eu
case "${0##*/}" in
  sed)
    if [[ $1 = -n && $2 = 's/^needs //p' ]]; then
      printf '%s\n' "${@:3}" >> faults
      if [[ $FAIL = read && $* = *Survey_1000_ab.lines* ]]; then
        "$REAL_TOOL" "$@"
        exit 17
      fi
    fi ;;
  paste)
    if [[ $* = '-sd, _1000_aa' ]]; then
      echo paste >> faults
      if [[ $FAIL = always || ! -e retried ]]; then
        touch retried
        echo alpha
        exit 17
      fi
    fi ;;
  tr)
    if [[ $1 = ';' && $2 = '\n' && /proc/self/fd/0 -ef $TARGET ]]; then
      echo tr >> faults
      # A downstream grep returns 1 for no rows and 0 for a valid prefix.
      if [[ $FAIL = empty ]]; then exit 17; fi
      echo 'code 9 8 8 0 prefix'
      exit 1
    fi ;;
  grep)
    if [[ $TARGET = stubs && $1 = '^stub' && $2 = items ]] ||
       [[ $TARGET = missing && $1 = '^missing' && $2 = items ]] ||
       [[ $TARGET = final && $1 = . && ! -e faults ]] ||
       [[ -z $TARGET && $1 = -oE && $2 = *'needs|code|'* ]]; then
      echo grep >> faults
      exit 2
    fi ;;
  uniq)
    if [[ $1 = -d ]]; then
      echo uniq >> faults
      cat > /dev/null
      exit 2
    fi ;;
  cat)
    if [[ $TARGET = graph && ${1:-} = -- ]]; then shift; fi
    if [[ $TARGET = graph && ${1:-} = Survey*.lines ]]; then
      printf '%s\n' "$@" >> faults
      exec "$REAL_TOOL" "$@"
    fi
    if [[ $TARGET = statics && ${1:-} = statics ]]; then
      echo cat >> faults
      head -n 1 statics
      exit 17
    fi ;;
  cut)
    if [[ $TARGET = duplicate && $1 = '-d ' && $2 = -f2 && ${3:-} = items ]]; then
      echo cut >> faults
      "$REAL_TOOL" "$@" | head -n 2
      exit 17
    fi
    if [[ $TARGET = stubs && $1 = '-d ' && $2 = -f6- && /proc/self/fd/1 -ef stubs ]]; then
      echo cut >> faults
      "$REAL_TOOL" "$@"
      exit 1
    fi ;;
esac
exec "$REAL_TOOL" "$@"
"""


class BootstrapSurvey(unittest.TestCase):
    def assemble(self, *, tool=None, fail="always", target="", empty="", jobs=1,
                 statics=None, **settings):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = work = Path(tmp.name)
        (work / "src").mkdir()
        (work / "src/Lib.antt").write_text("pub mod Whole\n")
        driver = work / "bootstrap"
        driver.mkdir()
        for name in ("assemble.sh", "modules.sh", "assembly-limits.sh", "imports", "Compiled.antt"):
            shutil.copyfile(BOOTSTRAP / name, driver / name)
        antt = work / "antt"
        antt.write_text(ANTT, encoding="utf-8")
        antt.chmod(0o755)
        env = {"PATH": os.environ["PATH"], "ANTT": str(antt), "JOBS": str(jobs), "EMPTY": empty}
        env.update(settings, TARGET=target)
        if statics is not None:
            (work / "statics").write_text(statics)
        if fail == "redirect":
            (work / "stubs").mkdir()
        if tool:
            shim = work / tool
            shim.write_text(FAULT)
            shim.chmod(0o755)
            env.update(PATH=f"{work}:{env['PATH']}", REAL_TOOL=shutil.which(tool),
                       FAIL=fail)
        self.output = work / "program"
        self.output.write_bytes(b"stale program")
        result = subprocess.run(
            ["bash", "bootstrap/assemble.sh", self.output.name], cwd=work, env=env,
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15,
        )
        self.calls = (work / "trace").read_text().splitlines()
        if tool:
            self.assertTrue((work / "faults").is_file(), f"{tool} fault did not run")
            self.attempts = (work / "faults").read_text().splitlines()
        return result

    def assert_stopped(self, tool, jobs=1, **kwargs):
        result = self.assemble(tool=tool, jobs=jobs, **kwargs)
        initial = ("src/StepSurveyMain.antt value", "src/StepSurveyRuntime.antt value")
        if "statics" in kwargs:
            initial += ("src/StepSurvey_1000_aa.antt value",)
        later = [call for call in self.calls if not call.endswith(initial)]
        self.assertEqual((result.returncode != 0, os.path.lexists(self.output), later),
                         (True, False, []), result.stderr)
        if tool:
            self.assertEqual(self.attempts, [tool] * jobs)
        return result

    def test_failed_batch_read_after_valid_prefix(self):
        self.assert_stopped(tool="paste", jobs=2)

    def test_failed_normal_form_projection(self):
        for target in ("SurveyRuntime", "SurveyMain"):
            for fail in ("empty", "prefix"):
                with self.subTest(target=target, fail=fail):
                    self.assert_stopped(tool="tr", target=target, fail=fail)

    def test_grep_error_is_not_an_empty_survey(self):
        self.assert_stopped(tool="grep")

    def assert_program(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.output.read_bytes(), (7).to_bytes(8, "little"))
        self.assertTrue(os.access(self.output, os.X_OK))

    def test_item_refusals(self):
        for target, message in (
            ("missing", "error: the program needs, and has no MIR or layout for, static_item 17"),
            ("duplicate", "error: two items have the hash 9007199254740993"),
        ):
            with self.subTest(target=target):
                result = self.assert_stopped(None, target=target)
                self.assertEqual(result.stderr, message + "\n")

    def test_item_validation_failures(self):
        for tool, target in (("grep", "missing"), ("cut", "duplicate"), ("uniq", "duplicate")):
            with self.subTest(tool=tool):
                self.assert_stopped(tool, target=target)
        with self.subTest(tool="final grep"):
            self.assert_stopped("grep", target="final", empty="SurveyMain")

    def test_static_selection(self):
        for statics, expected in ((None, "15 ∷ 12 ∷ []"), ("", "[]"),
                                  ("12\n2001\n15\n", "12 ∷ 2001 ∷ 15 ∷ []")):
            with self.subTest(statics=statics):
                self.assert_program(self.assemble(target="statics", statics=statics))
                module = self.work / "src/Statics.antt"
                self.assertEqual(module.read_text().splitlines()[-1], "value = " + expected)

    def test_failed_static_read_after_valid_prefix(self):
        self.assert_stopped("cat", target="statics", statics="12\n2001\n15\n")

    def test_stub_projection(self):
        self.assert_program(self.assemble(target="stubs"))
        self.assertEqual((self.work / "stubs").read_bytes(), b"function_item (callee 7 C.no_args)\n")
        self.assert_program(self.assemble(empty="SurveyMain"))
        self.assertEqual((self.work / "stubs").read_bytes(), b"")

    def test_failed_stub_projection(self):
        for tool in ("grep", "cut", None):
            with self.subTest(tool=tool):
                self.assert_stopped(tool=tool, target="stubs", fail="always" if tool else "redirect")

    def test_valid_empty_projection(self):
        for empty, kept in (("SurveyMain", "code 1 8 8 0 runtime"),
                            ("SurveyRuntime", "code 2 8 8 0 main")):
            with self.subTest(empty=empty):
                self.assert_program(self.assemble(empty=empty))
                self.assertEqual((self.work / f"{empty}.lines").read_bytes(), b"")
                self.assertEqual((self.work / "items").read_text(), kept + "\n")
                self.assertFalse(any("StepSurvey_" in call for call in self.calls))

    def test_discovery_reads_each_round_once_and_keeps_all_items(self):
        # Two workers share a dependency. The next round points back to both roots.
        first = ["root", *(f"seed{i}" for i in range(100, 139))]
        batches = {"1000_aa": first, "1000_ab": ["static_item 12"],
                   "1001_aa": ["alpha", "beta", "common"], "1002_aa": ["empty"]}
        files = ["SurveyRuntime.lines", "SurveyMain.lines", "SurveyStatics.lines",
                 *(f"Survey_{batch}.lines" for batch in batches)]
        for tool in ("sed", "cat"):
            with self.subTest(tool=tool):
                result = self.assemble(target="graph", statics="12\n", jobs=2, tool=tool, fail="none")
                self.assert_program(result)
                self.assertCountEqual(self.attempts, files)
                self.assertEqual([s for s in result.stderr.splitlines() if s.startswith("survey:")],
                                 ["survey: 41 items", "survey: 3 items", "survey: 1 items"])
                for batch, requests in batches.items():
                    module = self.work / f"src/StepSurvey_{batch}.antt"
                    self.assertEqual(module.read_text().splitlines()[-1],
                                     "value = survey Whole [ " + ",".join(requests) + " ]")
                self.assertEqual((self.work / "Survey_1002_aa.lines").read_bytes(), b"")
                self.assertEqual((self.work / "seen").read_text().splitlines(),
                                 sorted(request for group in batches.values() for request in group))
                self.assertEqual((self.work / "items").read_text().splitlines(), [
                    "code 1 8 8 0 runtime", "code 2 8 8 0 main", "code 3 8 8 0 root",
                    "data 4 8 8 0 static_item 12", "code 5 8 8 0 common",
                ])

    def test_failed_discovery_read_after_complete_rows(self):
        result = self.assemble(target="graph", statics="12\n", jobs=2, tool="sed", fail="read")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Survey_1000_ab.lines", self.attempts)
        self.assertFalse(os.path.lexists(self.output))
        self.assertFalse((self.work / "items").exists())
        self.assertCountEqual([call.split()[-2] for call in self.calls], [
            "src/StepSurveyRuntime.antt", "src/StepSurveyMain.antt",
            "src/StepSurvey_1000_aa.antt", "src/StepSurvey_1000_ab.antt",
        ])

    def test_final_merge_requires_already_scanned_files(self):
        result = self.assemble(target="graph", statics="12\n", jobs=2, tool="cat", LOSE="1")
        self.assertTrue((self.work / "saved").is_file())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Survey_1000_aa.lines", self.attempts)
        self.assertFalse(os.path.lexists(self.output))
        self.assertTrue(all("src/StepSurvey" in call for call in self.calls))

    def survey_batches(self, sizes, **settings):
        requests = [f"req{i}" for i in range(100, 100 + sum(sizes))]
        self.assert_program(self.assemble(target="batches", jobs=2, BATCH="23", BATCH_BYTES="400",
                                          REQUESTS=str(len(requests)), **settings))
        self.assertEqual((self.work / "seen").read_text().splitlines(), requests)
        logs = sorted((self.work / "src").glob("StepSurvey_*.antt.calls"))
        self.assertEqual(len(logs), len(sizes))
        start = 0
        for index, (log, size) in enumerate(zip(logs, sizes)):
            term = "value = survey Whole [ " + ",".join(requests[start:start + size]) + " ]"
            attempts = 2 if index == 1 and settings.get("RETRY") else 1
            self.assertEqual(log.read_text().splitlines(), [term] * attempts)
            start += size
        rows = (self.work / "items").read_text().splitlines()
        self.assertEqual([row.split()[-1] for row in rows], ["runtime", "main", *requests])
        files = [self.work / "items", self.work / "Layout", *self.work.glob("Entries*")]
        return {path.name: path.read_bytes() for path in files}

    def test_independent_survey_batch(self):
        # With two jobs and 101 requests, the fair share rounds up to 51.
        original = self.survey_batches([23, 23, 23, 23, 9])
        for cap, sizes in (("40", [40, 40, 21]), ("50", [50, 50, 1]), ("1200", [51, 50])):
            with self.subTest(cap=cap):
                options = {"RATTLE_BOOTSTRAP_SURVEY_BATCH": cap}
                if cap == "50":
                    options["RETRY"] = "1"
                self.assertEqual(self.survey_batches(sizes, **options), original)

    def test_short_round_keeps_original_minimum(self):
        # The <40 branch precedes the BATCH cap, even when BATCH is 23.
        self.survey_batches([40, 37])

    def test_complete_batch_including_retry(self):
        for tool, jobs in ((None, 1), ("paste", 2)):
            with self.subTest(tool=tool, jobs=jobs):
                self.assert_program(self.assemble(tool=tool, jobs=jobs, fail="once"))
                batches = [call for call in self.calls if "StepSurvey_" in call]
                self.assertEqual(len(batches), 1)
                module = self.work / "src/StepSurvey_1000_aa.antt"
                self.assertEqual(module.read_text().splitlines()[-1],
                                 "value = survey Whole [ alpha,beta ]")
                if tool:
                    self.assertEqual(self.attempts, ["paste", "paste"])
                self.assertEqual((self.work / "seen").read_text(), "alpha\nbeta\n")
                self.assertEqual((self.work / "items").read_text().splitlines(), [
                    "code 1 8 8 0 runtime", "code 2 8 8 0 main",
                    "code 3 8 8 0 alpha", "code 4 8 8 0 beta",
                ])


if __name__ == "__main__":
    unittest.main()
