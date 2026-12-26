#!/bin/bash
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
# Rattle Community adapted fixtures from tests/prover/advice.sh and refusals.sh
# to check theorem reports against a trusted Linux build.
set -euo pipefail
export LC_ALL=C
root=$(realpath -e "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
rattle=$(realpath -e "${RATTLE:-$root/build/rattle}")
cd "$root"
out=$(realpath -e bazel-bin)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

# Use the same checked logic and library inputs as native_typing.sh.
inputs=(--logic-hashes "$out/bazel/logic.hashes" --checked-logic "$out/bazel/checked_logic")
sed -En '/name = "(compiler_logic|stated_logic|logic)"/,/^\)/ s|.*"//(.*)": "(.*)",|\1 \2|p' \
  bazel/BUILD.bazel > "$work/libraries"
while read -r folder library; do
  case $folder in
    antt:std) folder=antt/lib ;;
    antt:native) folder=antt/lib/native ;;
    antt:reals) folder=antt/lib/reals ;;
    antt:text) folder=antt/lib/native-text ;;
    antt:*) folder=antt/port/${folder#antt:} ;;
    logic/linux/table) folder=$out/../../../external/+call_table+call_table ;;
  esac
  inputs+=(--logic "$library=$folder/src")
done < "$work/libraries"
for crate in core os global access heap alloc std; do
  stem=$out/library/$crate/$crate
  inputs+=(--interface "$stem.rti" --codegen-interface "$stem.rtc" --contracts "$stem.contracts")
done

mkdir "$work/src"
src=$work/src/lib.rt
printf '%s\n' 'pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic' > "$work/Lib.antt"
auto=(--antt "Lib.antt=$work/Lib.antt")

refused() {
  local name=$1 step=$2 status=0
  shift 2
  "$rattle" "$step" --crate-name blank --threads 1 --output "$work/$name.out" "$@" "$src" \
    > "$work/$name.stdout" 2> "$work/$name.stderr" || status=$?
  if [[ $status != 1 || -e $work/$name.out ]] || grep -Fq 'compiler bug' "$work/$name.stderr"; then
    echo "Unexpected $name result (exit $status)" >&2
    cat "$work/$name.stderr" >&2
    exit 1
  fi
}

# The tactic proves the intermediate arithmetic, leaving only the final addition.
cat > "$src" <<'RT'
fn f(a: u8) -> u8 {
    let half = a / 2 + 1;
    half + a
}
#[total] fn g(a: &u8) { while *a > 9 {} }
RT
refused plain theorem "${inputs[@]}" "${auto[@]}"
refused mixed theorem --goals-json "${inputs[@]}" "${auto[@]}"
test ! -s "$work/plain.stdout"
cmp "$work/plain.stderr" "$work/mixed.stderr"
refused trial theorem --goals-json --trial "${inputs[@]}" "${auto[@]}"
cmp "$work/trial.stdout" "$work/mixed.stdout"

# A report write failure must keep the original refusal and never create a theorem.
if [[ -c /dev/full ]]; then
  status=0
  "$rattle" theorem --crate-name blank --threads 1 --output "$work/full.out" --goals-json \
    "${inputs[@]}" "${auto[@]}" "$src" > /dev/full 2> "$work/full.stderr" || status=$?
  [[ $status == 1 && ! -e $work/full.out ]]
  grep -Fq 'has goals that' "$work/full.stderr"
  grep -Fq "can't write the goal report" "$work/full.stderr"
fi

cat > "$src" <<'RT'
macro_rules! twice { ($x:expr) => {{ let a = $x; a + a }} }
fn f(a: u8) -> u8 {
  let b = twice!(a);
  b + 1
}
RT
refused macro theorem --goals-json "${inputs[@]}"

# Only the human-readable report is capped at 100 errors.
printf 'fn f%d(a: u8) -> u8 { a + 1 }\n' {1..101} > "$src"
refused many theorem --goals-json "${inputs[@]}"

# A checker error with no goals still has a report. Earlier errors have none.
echo 'fn f(a: u8) -> u8 { a / 2 + 1 }' > "$src"
refused none theorem --goals-json "${inputs[@]}" --only absent
grep -Fq "no function's name starts with" "$work/none.stderr"
refused option interface --goals-json
test ! -s "$work/option.stdout"
grep -Eq -- 'theorem.*--goals-json|--goals-json.*theorem' "$work/option.stderr"

"$rattle" theorem --goals-json --crate-name blank --threads 1 --output "$work/pass.theorem" \
  "${inputs[@]}" "${auto[@]}" "$src" > "$work/pass.stdout"
test -s "$work/pass.theorem"
test ! -s "$work/pass.stdout"

echo 'fn bad() -> u8 { true }' > "$src"
refused frontend theorem --goals-json "${inputs[@]}"
test ! -s "$work/frontend.stdout"
grep -Fq 'lib.rt:' "$work/frontend.stderr"

python3 -IB - "$work" <<'PY'
import json
from pathlib import Path
import re
import sys

work = Path(sys.argv[1])
headers = {
    "unanswered": "proofs/ doesn't answer",
    "tactic_failed": "its tactic doesn't prove",
}


def check(case, count, expected):
    report = json.loads((work / f"{case}.stdout").read_bytes())
    text = (work / f"{case}.stderr").read_text(encoding="utf-8")
    assert text.endswith(f"found {count} error{'s' if count != 1 else ''}\n"), case
    assert set(report) == {"schema", "error_count", "groups"}, report
    assert type(report["schema"]) is int and report["schema"] == 1, report
    assert type(report["error_count"]) is int and report["error_count"] == count, report
    groups = report["groups"]
    assert isinstance(groups, list) and len(groups) == len(expected), report
    assert {group["function"] for group in groups} == expected.keys(), report
    for group in groups:
        name = group["function"]
        kind, goals = expected[name]
        assert group == {"kind": kind, "function": name, "goals": [
            {"name": goal, "line": line} for goal, line in goals
        ]}, group
        assert all(type(goal["line"]) is int for goal in group["goals"]), group

    blocks = re.split(r"^error: ", text, flags=re.M)[1:]
    assert len(blocks) == min(100, count), case
    for block in blocks:
        if not expected:
            continue
        header = block.splitlines()[0]
        name = header.split("`")[1]
        kind, goals = expected[name]
        assert header == f"`{name}` has goals that {headers[kind]}", header
        shown = re.findall(r"^    goal ([^,\s]+), line (\d+) : ", block, re.M)
        assert [(goal, int(line)) for goal, line in shown] == goals, block


check("mixed", 2, {
    "f": ("tactic_failed", [("overflow_add-result", 3)]),
    "g": ("unanswered", [(f"loop-a-{part}", 5) for part in ("init", "preserved", "smaller")]),
})
check("macro", 1, {
    "f": ("unanswered", [("twice!overflow_add-b", 3), ("overflow_add-result", 4)]),
})
check("many", 101, {
    f"f{i}": ("unanswered", [("overflow_add-result", i)]) for i in range(1, 102)
})
check("none", 1, {})
PY
echo "Theorem JSON matched the goals and preserved stderr, status and output behavior."
