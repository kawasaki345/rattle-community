#!/bin/bash
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
# Modified by Rattle Community to validate batches and registrations, propagate survey failures and group pieces.

# assemble.sh OUTPUT: compiles the MIR in this folder's module Whole, a `Source`, to an executable.
#
# The program has the statics that it reaches, or those whose ids are in the file `statics`, in order.

set -euo pipefail
shopt -s inherit_errexit

here=$(dirname "$(realpath "$0")") output=$(realpath "$1")
source "$here/assembly-limits.sh"
: "${BATCH:=300}"
survey_batch_size=${RATTLE_BOOTSTRAP_SURVEY_BATCH-$BATCH}
export imports=$here/imports
source "$here/modules.sh"
rm -f "$output"

# Hints for the backend, which checks them. Each round surveys the items that the last one found.
survey() {
  echo "$2" | evaluate "$1" 'List String' "${@:3}"
  # A survey can have no rows. Accept grep's no-match status only, so
  # pipefail still propagates a failed read or projection by tr.
  tr ';' '\n' < "$1" |
    { grep -oE '(needs|code|stub|missing|constant|data|zeros|local) [^"]*[^" ]' || [ $? = 1 ]; } > "$1.lines"
}
survey_batch() {
  local items
  items=$(paste -sd, "$1") || return $?
  survey "Survey$1" "survey Whole [ $items ]" Whole
}
export -f survey survey_batch

rm -f _* Survey* Entries* Piece* Count src/{StepSurvey,StepPiece,Entries}*
sed -Ei '/Survey|Piece|Entries|Compiled/d' src/Lib.antt
survey SurveyRuntime "survey_runtime"
survey SurveyMain "first_need Whole" Whole
pending=(SurveyMain.lines SurveyRuntime.lines)
if [[ -e statics ]]; then
  sed 's/^/needs static_item /' statics > SurveyStatics.lines
  pending+=(SurveyStatics.lines)
fi
survey_rows=("${pending[@]}")
: > seen
for ((round = 1000; ; round++)); do
  # Earlier requests are already in seen. Only the last completed round
  # can add work. Keep the exact file list so a missing result fails the read.
  sed -n 's/^needs //p' "${pending[@]}" | sort -u | comm -23 - seen > new
  [ -s new ] || break
  count=$(wc -l < new)
  echo "survey: $count items" >&2
  sort -o seen seen new
  lines=$(((count + JOBS - 1) / JOBS))
  split --lines=$((lines < 40 ? 40 : lines > survey_batch_size ? survey_batch_size : lines)) new "_${round}_"
  batches=("_${round}_"*)
  printf '%s\n' "${batches[@]}" | each survey_batch
  pending=()
  for batch in "${batches[@]}"; do pending+=("Survey$batch.lines"); done
  survey_rows+=("${pending[@]}")
done

# Each line has an item's kind, hash, size, alignment and count of pointers, and then the item.
cat "${survey_rows[@]}" | grep -v '^needs' | sort -u | sort -s -k2,2n > items
# Only an empty diagnostic stream succeeds. Keep both pipelines outside
# conditionals so pipefail also stops assembly on a failed producer.
reject_diagnostics() {
  if grep .; then return 1; else [ $? = 1 ]; fi
}
{ grep '^missing' items || [ $? = 1 ]; } | cut -d' ' -f6- |
  sed 's/^/error: the program needs, and has no MIR or layout for, /' | reject_diagnostics >&2
cut -d' ' -f2 items | uniq -d | sed 's/^/error: two items have the hash /' | reject_diagnostics >&2
{ grep '^stub' items || [ $? = 1 ]; } | cut -d' ' -f6- > stubs
echo "$(wc -l < stubs) functions aren't compiled, and overflow if they are called; $PWD/stubs lists them" >&2

# Writes a module of entries for each batch, and the term for the hints.
awk -v batch="$BATCH" -v bytes="${BATCH_BYTES:-300000}" '
  function pages(size) { return (int(size / 4096) + 1) * 4096 }
  function entries(low, high,   middle) {
    if (low > high) return "no_entries"
    middle = int((low + high) / 2)
    return "(entry " entries(low, middle - 1) " " key[middle] " (at (" item[middle] ") " offset[middle] ") " entries(middle + 1, high) ")"
  }
  function batches(low, high,   middle) {
    if (low == high) return term[low]
    middle = int((low + high + 1) / 2)
    return "(split " batches(low, middle - 1) " " first_key[middle] " " start[middle] " " batches(middle, high) ")"
  }
  function lay(section, cursor,   low, n, i, w, count) {
    low = made + 1
    for (i = 1; i <= lines[section] || made < low; ) {
      start[++made] = cursor; count = 0
      for (n = 0; n < batch && cursor - start[made] < bytes && i <= lines[section]; i++) {
        split(line[section, i], w, " ")
        key[++n] = w[2]; offset[n] = int((cursor + w[4] - 1) / w[4]) * w[4]
        item[n] = substr(line[section, i], length(w[1] w[2] w[3] w[4] w[5]) + 6)
        cursor += slot(w[3], w[4]); count += 24 * w[5]
      }
      first_key[made] = key[1]
      print entries(1, n) > ("Entries" made); close("Entries" made)
      term[made] = "(batch (record { start = " start[made] "; end = " cursor "; pointers = " count "; entries = λ _. Entries" made " }))"
    }
    return batches(low, made)
  }
  function slot(size, align,   room) { room = int((size + align + 14) / 16) * 16; return room < 16 ? 16 : room }
  { section = $1 == "stub" ? "code" : $1; line[section, ++lines[section]] = $0; size[section] += slot($3, $4); pointers += 24 * $5 }
  END {
    rodata = 4096 + pages(pointers); text = rodata + pages(size["constant"]); data = text + pages(size["code"])
    bss = data + pages(size["data"]); locals = bss + pages(size["zeros"]) + 4096
    printf "record { sizes = record { pointers = %d; rodata = %d; text = %d; variables = %d; bss = %d; locals = %d };",
      pointers, size["constant"], size["code"], size["data"], size["zeros"], size["local"]
    printf " rodata = %s; text = %s;", lay("constant", rodata), lay("code", text)
    printf " variables = %s; bss = %s; locals = %s }\n", lay("data", data), lay("zeros", bss), lay("local", locals)
  }' items > Layout
for entries in Entries*; do define "$entries" Entries < "$entries"; done
define Layout Hints Entries* < Layout
# The ids go in a search tree, which has to be given them out of order.
if [ -e statics ]; then
  listed=$(cat statics)
else
  listed=$(sed -n '/ static_item 2001$/d; s/.* static_item //p' items |
    awk '{ print NR * 7919 % 10007, $1 }' | sort -n | cut -d' ' -f2)
fi
list $listed | define Statics 'List ℕ'

# The theorem's other premise.
printf '%s\n' 'from Build.Whole use value as Whole' 'from RattleLanguage.Target use x86_64' 'from std.Path use refl, ◌≡◌' \
  'pub value : Whole.declarations.target ≡ x86_64' 'value = refl' > src/Target.antt
register_module Target
"$ANTT" check --step-limit 400000000000 --memory-limit 256GiB src/Target.antt > target.log 2>&1 || { cat target.log >&2; exit 1; }

# The theorem, for the modules that the pieces are computed from, in the same cache.
cp "$here/Compiled.antt" src
register_module Compiled
"$ANTT" check --step-limit 400000000000 --memory-limit 256GiB src/Compiled.antt > proof.log 2>&1 || { cat proof.log >&2; exit 1; }

# The executable. The backend's theorem is about these pieces, in order, if each has a value.
piece() {
  echo "piece Whole Statics Layout $1" | evaluate "Piece$1" 'Option (List ℕ)' Whole Statics Layout
  # GNU printf reads a leading zero as octal. Accept the same decimal
  # words as grouped results and compare the complete row, including LF.
  grep -a -m1 -xE 'some (\[\]|\(((0|[1-9][0-9]*) ∷ )+\[\]\))' "Piece$1" | cmp -s - "Piece$1" ||
    { echo "error: piece $1 has no value" >&2; return 1; }
}
export -f piece
echo "piece_count Layout" | evaluate Count ℕ Layout
# Theorem.has_first requires piece zero. Reject a zero, noncanonical or
# overflowing count before Bash arithmetic can skip the completeness check.
count=$(cat Count)
check_assembly_limit Count "$count"
printf '%s\n' "$count" | cmp - Count
echo "code: $count pieces" >&2
if [[ ${RATTLE_BOOTSTRAP_PIECE_GROUP-1} == 1 ]]; then
  seq 0 "$((count - 1))" | each piece
else
  source "$here/piece-groups.sh"
  piece_groups "$count" "$RATTLE_BOOTSTRAP_PIECE_GROUP"
fi
for ((index = 0; index < count; index++)); do
  { grep -oE '[0-9]+' "Piece$index" || [ $? = 1 ]; } | xargs -r printf '%016X\n'
done | sed -E 's/(..)(..)(..)(..)(..)(..)(..)(..)/\8\7\6\5\4\3\2\1/' | basenc --base16 --decode > executable
chmod +x executable
mv executable "$output"
