#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Compare the bootstrap call table with the layout specified by call_table.bzl.
set -euo pipefail
export LC_ALL=C
root=$(realpath -e "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath -e "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
mkdir -p bazel logic/linux/table bin
cp "$root/bazel/rust.bzl" bazel/
export X86_MODEL=$work/model
lock=logic/linux/table/model.lock
header=$'-- Copyright Example\n-- SPDX-License-Identifier: Apache-2.0'

# The digest covers the original body, before renaming and without its license.
locked() {
  local path=$1 module=${1#*/*/*/} hash
  mkdir -p "$X86_MODEL/${path%/*}" "$(dirname "expected/src/$module")"
  printf '%s\n%s\n' "$header" "$2" > "$X86_MODEL/$path"
  hash=$(printf '%s\n' "$2" | sha256sum)
  printf '%s  %s\n' "${hash%% *}" "$path" >> manifest
  printf '%s:\n%s\n\n' "$module" "$header" >> expected/HEADERS
  printf '%s\n' "$3" > "expected/src/$module"
}

locked x86/antt/X86/Zed/Beta.antt 'use X86User.Root.Child' 'use RattleCallTable.Root.Child'
locked x86-user/antt/X86User/Root/Child.antt '-- X86.lower' '-- X86.lower'
locked x86/antt/X86/Zed/Alpha.antt 'use X86.Zed.Beta' 'use RattleCallTable.Zed.Beta'
locked x86-user/antt/X86User/Root.antt 'pub mod Child' 'pub mod Child'
# First occurrence determines order. Root.antt supersedes Root/Lib.antt
# even though its child appeared earlier in the lock.
printf 'pub mod Zed\npub mod Root\n' > expected/src/Lib.antt
printf 'pub mod Beta\npub mod Alpha\n' > expected/src/Zed/Lib.antt

cat > bin/fault <<'SH'
#!/bin/bash
set -eu
tool=${0##*/}
if [[ $tool = "$FAULT" ]]; then
  case "$tool:$*" in
    grep:*'pub mod Zed'*) [[ -s ${!#} ]] || exec /usr/bin/grep "$@" ;;
    cut:*model.lock) /usr/bin/cut "$@" | head -n 1 ;;
    tr:*) read -r path; echo "${path%%/*}" ;;
    wc:-l) /usr/bin/wc "$@"; touch "$HIT"; exit 17 ;;
    cat:*model.lock) /usr/bin/cat "$@" ;;
    *) exec "/usr/bin/$tool" "$@" ;;
  esac
  touch "$HIT"
  exit 2
fi
exec "/usr/bin/$tool" "$@"
SH
chmod +x bin/fault
for tool in grep cut tr wc cat; do ln -s fault "bin/$tool"; done

failures=0
run() {
  local mode=$1 status=0 hit=$work/$1.hit
  FAULT=$mode HIT=$hit timeout 10 bash -euo pipefail -c '
    source "$1/bootstrap/steps.sh"
    export PATH=$PWD/bin:$PATH
    write_call_table "$2/src"
  ' bash "$root" "$mode" > "$mode.log" 2>&1 || status=$?

  # Older indexing commands may disappear. If unused, require the complete
  # expected tree. A failed read of the lock must always be exercised.
  if [[ $mode = cat && ! -e $hit ]]; then
    echo 'Lock read fault did not run' >&2
  elif [[ $mode = bad || $mode = blank || $mode = spaces || -e $hit ]]; then
    if ((status > 0 && status < 124)); then return; fi
    echo "$mode did not reject the failed input (exit $status)" >&2
  elif [[ $status = 0 ]] && diff -ru expected "$mode"; then
    return
  else
    echo "$mode failed to generate the expected call table (exit $status)" >&2
    cat "$mode.log" >&2
  fi
  ((failures += 1))
}

cp manifest "$lock"
for mode in normal grep cut tr wc cat; do run "$mode"; done
# One final newline is normal. A second one is an empty entry.
echo >> "$lock"
run blank
cp manifest "$lock"
printf '  \t\n' >> "$lock"
run spaces
head -c -1 manifest > "$lock"
run unterminated
echo '-- changed after locking' >> "$X86_MODEL/x86-user/antt/X86User/Root.antt"
run bad
((failures == 0))
echo 'Call table checks passed.'
