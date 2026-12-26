#!/bin/bash
# Check contract diagnostics with a trusted compiler and matching Bazel logic.
# This runs the contracts step only. It does not establish a proof verdict.
set -euo pipefail
export LC_ALL=C
repo=$(realpath -e "$(dirname "$0")/..")
root=$(realpath -e "${RATTLE_ROOT:-$repo/rattle}")
rattle=$(realpath -e "${RATTLE:-$root/build/rattle}")
cd "$root"
out=$(realpath -e bazel-bin)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

# Keep the order of the logic libraries from the Bazel build.
logic=(--logic-hashes "$out/bazel/logic.hashes")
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
  logic+=(--logic "$library=$folder/src")
done < "$work/libraries"

check_refusal() {
  python3 -IB -X utf8 - "$repo" "$1" "$2" <<'PY'
from pathlib import Path
import sys

_, repo, pattern, errors = sys.argv
sys.path.insert(0, repo)
from app.rattle_diagnostics import parse

# Columns count characters. The macro points to its invocation.
column = 126 if pattern == "macro" else 51
if pattern == "macro":
    phrase = "a `$name` would match anything in a pattern"
elif pattern == "LIMIT":
    phrase = "`LIMIT` in a pattern isn't the constant"
else:
    phrase = f"`{pattern}` in a pattern isn't a value"

try:
    text = Path(errors).read_bytes().decode("utf-8")
    report = parse(text)
except ValueError:
    sys.exit("Malformed compiler diagnostic")
if phrase not in text.partition("\n")[0]:
    sys.exit("Unexpected contract error")
if report != {"count": 1, "diagnostics": [{"line": 1, "column": column}]}:
    sys.exit("Unexpected contract error location")
PY
}

failed=0
for pattern in payload IH LIMIT 1u8 -1 "'a'" n+1 'x∷[]' macro macro_ok direct; do
  case "$pattern" in
    macro) text='macro_rules! m { ($n:literal) => { fn main() -> u8 ensures { let ($n , b) : ℕ × ℕ = (result , 2) in result ≡ $n } { 7 } }; } m!(3);' ;;
    macro_ok) text='macro_rules! m { ($n:literal) => { fn main() -> u8 ensures { let (a , b) : ℕ × ℕ = ($n , 2) in result ≡ a } { 7 } }; } m!(7);' ;;
    direct) text='pub const LIMIT: u8 = 7; fn main() -> u8 ensures { result ≡ types.LIMIT } { 7 }' ;;
    *) text="pub const LIMIT: u8 = 7; fn main() -> u8 ensures { elim (Some result) [ Some $pattern ↦ ⊤ | _ ↦ ⊥ ] } { 3 }" ;;
  esac
  dir="$work/$pattern"
  mkdir -p "$dir/src"
  printf '%s\n' "$text" > "$dir/src/main.rt"
  status=0
  ANTT_CACHE_DIR="$dir/cache" "$rattle" contracts --crate-name app --library-crates app \
    --threads 1 --output "$dir/app.contracts" "${logic[@]}" --untracked "$dir/src/main.rt" \
    > "$dir/stdout" 2> "$dir/stderr" || status=$?

  case "$pattern" in
    payload|IH|macro_ok|direct)
      if [[ $status == 0 && -f $dir/app.contracts && -s $dir/app.contracts ]]; then continue; fi
      ;;
    *)
      if [[ $status == 1 && ! -e $dir/app.contracts && ! -L $dir/app.contracts ]] &&
         check_refusal "$pattern" "$dir/stderr"; then continue; fi
      ;;
  esac
  echo "Unexpected result for $pattern (exit $status)" >&2
  failed=$((failed + 1))
done
if ((failed)); then
  echo "$failed of 11 contract pattern cases failed." >&2
  exit 1
fi
echo "Contract patterns passed with 4 accepted inputs and 7 located refusals."
