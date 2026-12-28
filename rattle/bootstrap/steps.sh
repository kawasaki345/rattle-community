# Modified by Rattle Community for graph checks, resource settings, source identity and call table generation.
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0

# The steps of ../bootstrap.sh. A crate is named by its Bazel label, without the leading slashes.
#
# Each compiler runs under $RUN_UNDER, if that is set. That has to let it write only to its stage's folder,
# and end all of its processes before it returns.

export LC_ALL=C PATH=$PWD/build/cargo/release:$PATH CARGO_TARGET_DIR=$PWD/build/cargo
RUSTFLAGS=$(grep -o -- '-C[^"]*' bazel/rust.bzl | xargs)
export RUSTFLAGS RUSTC_WRAPPER=$PWD/bootstrap/for-musl.sh
unset CARGO_ENCODED_RUSTFLAGS
# These would choose another antt, or other limits than the compiler's.
unset ANTT TIME MAX_TYPE_DEPTH SEARCH_DEPTH MAX_MACRO_DEPTH
musl=x86_64-unknown-linux-musl
workspace=build/cargo/image
image=build/cargo/$musl/release/image

# The stage 1 driver launches independent processes, including through xargs.
# Give each its own single AnTT worker instead of multiplying the two pools.
bootstrap_antt() {
  local args=("$@") i mib limit=${RATTLE_BOOTSTRAP_ANTT_MIB:-}
  if [[ -n $limit ]]; then
    # modules.sh supplies a process size for parallel nf jobs. Keep a
    # smaller size, but cap the larger retries and cover serial calls too.
    for ((i = 0; i < ${#args[@]}; i++)); do
      [[ ${args[i]} = --process-memory ]] || continue
      if [[ ! ${args[i+1]-} =~ ^([1-9][0-9]{0,9})(MiB|GiB)$ ]]; then
        echo "error: invalid AnTT process size in bootstrap job" >&2
        return 2
      fi
      mib=${BASH_REMATCH[1]}
      if [[ ${BASH_REMATCH[2]} = GiB ]]; then mib=$((mib * 1024)); fi
      if ((mib > limit)); then args[i+1]=${limit}MiB; fi
      break
    done
    if ((i == ${#args[@]})); then args+=(--process-memory "${limit}MiB"); fi
  fi
  command antt "${args[@]}" -j 1
}

# Other tools source these functions without opting into bootstrap settings.
bootstrap_jobs=
antt_driver=
cargo_jobs=()
prepare_jobs() {
  [[ -v RATTLE_BOOTSTRAP_JOBS || -v RATTLE_BOOTSTRAP_ANTT_MIB ]] || return 0
  if [[ -v RATTLE_BOOTSTRAP_ANTT_MIB && ! $RATTLE_BOOTSTRAP_ANTT_MIB =~ ^[1-9][0-9]{0,5}$ ]]; then
    echo "error: RATTLE_BOOTSTRAP_ANTT_MIB must be an integer from 1 to 999999 without leading zeros" >&2
    return 2
  fi
  antt_driver=bootstrap_antt
  export -f bootstrap_antt
  [[ -v RATTLE_BOOTSTRAP_JOBS ]] || return 0
  local var cap
  for var in RATTLE_BOOTSTRAP_JOBS JOBS CARGO_BUILD_JOBS; do
    if [[ -v $var && ! ${!var} =~ ^[1-9][0-9]{0,3}$ ]]; then
      echo "error: $var must be an integer from 1 to 9999 without leading zeros" >&2
      return 2
    fi
  done
  bootstrap_jobs=$RATTLE_BOOTSTRAP_JOBS
  cap=$bootstrap_jobs
  if ((${CARGO_BUILD_JOBS:-$cap} < cap)); then cap=$CARGO_BUILD_JOBS; fi
  cargo_jobs=(--jobs "$cap")
}

name() {
  echo "${1##*[/:]}"
}

# The file of a crate's root module. A generated one is under build/.
root() {
  local candidate roots=()
  for candidate in "${1%:*}"/src/{lib,main}.rt "build/${1%:*}/src/lib.rt"; do
    if [[ -f $candidate ]]; then roots+=("$candidate"); fi
  done
  if ((${#roots[@]} != 1)); then
    echo "error: missing or ambiguous root for $1" >&2
    return 1
  fi
  echo "${roots[0]}"
}

dependencies() {
  [ "$1" = library/core ] || echo library/core
  sed -En 's|^ *(deps = \[)?"//([^"]*).*|\2|p' "${1%:*}/BUILD.bazel"
}

# Lists a crate and all those below it, each after its dependencies.
crates() (
  declare -A seen
  visit() {
    local dependency children
    case ${seen[$1]:-} in
      done) return 0 ;;
      active) echo "error: dependency cycle at $1" >&2; return 1 ;;
    esac
    seen[$1]=active
    # A command substitution in a for list would discard sed's failure status.
    children=$(dependencies "$1") || return 1
    for dependency in $children; do
      visit "$dependency" || return 1
    done
    seen[$1]=done
    echo "$1"
  }
  visit "$1"
)

# Fails if Cargo has put into this lock file a crate from outside that antt's lacks.
require_same_crates() {
  awk 'NR == FNR { known[$0]; next } /^(source|checksum) / && !($0 in known) { print; found = 1 } END { exit found }' \
    ../antt/Cargo.lock "$1" >&2 || { echo "error: $1 has crates that antt's lock file lacks" >&2; exit 1; }
}

# build_antt OPTION... Cargo runs in antt's folder, which chooses the toolchain.
# Its copy of antt's lock file changes only in the allocator.
build_antt() {
  # Give Cargo a workspace-relative path for the allocator. An external
  # patch path puts the checkout directory in the standalone executable.
  local standalone=build/cargo/standalone input
  mkdir -p "$standalone"
  for input in Cargo.toml Cargo.lock crates kernels tools; do
    ln -sfnT "../../../../antt/$input" "$standalone/$input"
  done
  ln -sfnT ../../../bootstrap/image "$standalone/allocator"
  install -D -m 644 ../antt/Cargo.lock build/cargo/antt/Cargo.lock
  env -C ../antt cargo build "${cargo_jobs[@]}" --release --package antt --target $musl "$@" \
    --manifest-path "$PWD/$standalone/Cargo.toml" \
    --config "resolver.lockfile-path='$PWD/build/cargo/antt/Cargo.lock'" \
    --config "patch.crates-io.mimalloc.path='$PWD/$standalone/allocator/for-antt'"
  require_same_crates build/cargo/antt/Cargo.lock
  install -D build/cargo/$musl/release/antt build/cargo/release/antt
}

# Writes the three crates that are computed from other sources. Their build files do the same.
generate_sources() {
  mkdir -p build/compiler/{backend/abi/tables/listings,proving/logic-hashes,cli/source-hash}/src
  {
    cat compiler/backend/abi/tables/listings/line.rt
    antt nf ${bootstrap_jobs:+-j 1} --whole --no-cache compiler/backend/abi/tables/assembly/src/Print.antt text | tr -d '"'
  } > build/compiler/backend/abi/tables/listings/src/lib.rt
  hash_logic | compiler/proving/logic-hashes/quote.sh > build/compiler/proving/logic-hashes/src/lib.rt
  hash_compiler | compiler/cli/source-hash/quote.sh > build/compiler/cli/source-hash/src/lib.rt
}

require_facade() {
  local entry=compiler/antt-facade/src/lib.rs
  [[ -f $entry ]] || { echo "error: missing $entry" >&2; return 1; }
}

# Both the standalone checker and the static image compile these modules.
# Git can leave the memory.rs symlink as a regular file containing its path.
require_image_sources() {
  local file target=../../third_party/llvm-libc/bootstrap/image/memory.rs
  for file in bootstrap/image/{allocator,memory}.rs; do
    if [[ ! -f $file || ! -r $file || ! -s $file ]]; then
      echo "error: missing, empty or unreadable $file" >&2
      return 1
    fi
    # Read to EOF. Only status 1 means the file was read without a match.
    if grep -Fx -e "$target" -e "$target"$'\r' "$file" >/dev/null; then
      echo "error: $file contains a link path. Restore the symlink or its Rust source." >&2
      return 1
    elif [[ $? != 1 ]]; then
      echo "error: failed to read $file" >&2
      return 1
    fi
  done
}

# Every stage puts this hash in the files that it writes. Keep the source
# list in sync with //compiler/cli:source_hash, including the Rust facade.
hash_compiler() {
  local graph crate entry folders=() sources facade files
  require_facade || return 1
  graph=$(crates compiler/cli/rattle) || return 1
  while read -r crate; do
    [[ $crate != compiler/cli/source-hash:* ]] || continue
    entry=$(root "$crate") || return 1
    folders+=("${entry%/*}")
  done <<< "$graph"
  sources=$(find "${folders[@]}" -name '*.rt') || return 1
  facade=$(find compiler/antt-facade/src -name '*.rs') || return 1
  mapfile -t files <<< "$sources"$'\n'"$facade"
  bazel/hash_sources.sh "${files[@]}"
}

# The license header of a file of the model of x86, if it has one. The locks' sums leave it out, so it has only comments.
model_header() {
  awk '(NR == 1 && !/^-- Copyright /) || !/^--( [^\r]*)?$/ { exit }
    { header = header $0 "\n" }
    /^-- (SPDX-License-Identifier: |Modified by )/ { printf "%s", header; exit }' "${X86_MODEL:-../x86-model}/$1"
}

model_body() {
  local lines
  lines=$(model_header "$1" | wc -l) || return 1
  tail -n +$((lines + 1)) "${X86_MODEL:-../x86-model}/$1"
}

# write_call_table FOLDER. It has to write the same modules as logic/linux/table/call_table.bzl,
# so it keeps their license headers beside that folder, in HEADERS.
write_call_table() {
  local lock sum file module parent part parts=()
  local -A seen=() children=()
  # Read once, including an unterminated last entry. Protect trailing blank
  # lines from command substitution so an empty entry still fails.
  lock=$(cat logic/linux/table/model.lock && printf .) || return 1
  lock=${lock%.}
  while read -r sum file; do
    if [[ -z $sum || -z $file ]]; then
      echo 'error: incomplete entry in logic/linux/table/model.lock' >&2
      return 1
    fi
    module=${file#*/*/*/}
    mkdir -p "$(dirname "$1/$module")"
    { echo "$module:"; model_header "$file"; echo; } >> "$1/../HEADERS"
    model_body "$file" > "$1/$module"
    echo "$sum  $1/$module" | sha256sum --check --status ||
      { echo "$file in the model of x86 differs from logic/linux/table/model.lock" >&2; exit 1; }
    sed -Ei 's/\bX86(User)?\.([A-Z])/RattleCallTable.\2/g' "$1/$module"
    # Accumulate the children of each parent in first-occurrence order.
    IFS=/ read -ra parts <<< "${module%.antt}"
    parent=$1
    for part in "${parts[@]}"; do
      if [[ ! ${seen[$parent/$part]+yes} ]]; then
        children[$parent]+="pub mod $part"$'\n'
        seen[$parent/$part]=1
      fi
      parent+=/$part
    done
  done <<< "${lock%$'\n'}"

  # A parent module in the lock takes precedence even if it came last.
  for parent in "${!children[@]}"; do
    [[ -e $parent.antt ]] || printf '%s' "${children[$parent]}" > "$parent/Lib.antt"
  done
}

# Lists the libraries of //bazel:stated_logic with their hashes. It fails if it finds none.
hash_logic() {
  rm -rf build/call-table
  write_call_table build/call-table/src

  sed -En '/name = "(compiler|stated)_logic"/,/^\)/ s|.*"//(.*)": "(.*)",|\1 \2|p' bazel/BUILD.bazel | grep . |
    sed 's|^antt:std|antt/lib|; s|^antt:native|antt/lib/native|; s|^antt:reals|antt/lib/reals|; s|^antt:|antt/port/|' |
    sed 's|^logic/linux/table|build/call-table|' |
    while read -r folder library; do
      files=$(find -L "$folder/src" -name '*.antt' -printf '%P\n' | sort)
      bash bazel/hash_library.sh "$library" "$folder/src" $files
    done
}

# reference_manifest CRATE. Write the source roots in dependency order.
reference_manifest() {
  local graph crate children dependency names entry
  graph=$(crates "$1") || return 1
  for crate in $graph; do
    children=$(dependencies "$crate") || return 1
    entry=$(root "$crate") || return 1
    names=()
    for dependency in $children; do names+=("$(name "$dependency")"); done
    echo "$(name "$crate") $PWD/$entry" "${names[@]}" || return 1
  done
}

# Budget at least the original 4 GiB per worker. A smaller JOB_MEMORY
# cannot bound serial retries or checks that run outside the batch pool.
reference_workers() {
  local fit=1 workers cpus ceiling gib=${JOB_MEMORY:-4} budget=()
  if [[ $gib =~ ^[1-9][0-9]{0,8}$ ]]; then
    if ((gib > 4)); then budget=(--worker-gib "$gib"); else gib=4; fi
    fit=$(awk -v gib="$gib" '/^MemAvailable:/ { print int($2 / (1075000 * gib)) }' /proc/meminfo) || fit=1
  fi
  [[ $fit =~ ^[1-9][0-9]{0,9}$ ]] || fit=1
  cpus=$(nproc) || return 1
  workers=${JOBS:-$((fit < cpus ? fit : cpus))}
  # MemAvailable can describe the entire host. Only reduce automatic
  # parallelism, and keep standalone rattle/ builds independent of Python.
  if [[ -z ${JOBS:-} && -f ../app/bootstrap_resources.py ]] &&
     command -v python3 >/dev/null &&
     ceiling=$(python3 -I -B ../app/bootstrap_resources.py --reference-ceiling "${budget[@]}") &&
     [[ $ceiling =~ ^[1-9][0-9]{0,3}$ ]] && ((ceiling < workers)); then
    workers=$ceiling
    echo "reference jobs limited by visible cgroup memory.max: $ceiling" >&2
  fi
  if [[ -n $bootstrap_jobs ]] && ((workers > bootstrap_jobs)); then
    workers=$bootstrap_jobs
  fi
  echo "reference jobs: $workers (JOBS=${JOBS:-auto}, memory estimate=$fit, CPUs=$cpus, ceiling=${bootstrap_jobs:-none})" >&2
  echo "$workers"
}

# compile_with_antt OUTPUT.
compile_with_antt() {
  local workers
  reference_manifest compiler/cli/bootstrap > "$1.crates" || return 1
  workers=$(reference_workers) || return 1
  ANTT=$antt_driver \
    JOBS=$workers WORK=$PWD/$1.work SKIPPED=$PWD/bootstrap/skipped UNCOMPILED=$PWD/bootstrap/uncompiled \
    reference/stage0/stage0.sh --unproved "$1.crates" "$1"
}

# A compiler may be hostile, so a link or a folder that it left is never moved, copied or followed.
require_plain_files() {
  local file
  for file; do
    [ -f "$file" ] && [ ! -L "$file" ] || { echo "error: $file is not a plain file" >&2; exit 1; }
  done
}

# step COMPILER FOLDER CRATE STEP ARGUMENT..
step() {
  ${RUN_UNDER:-} "$1" "$4" --library-crates core,os,access,heap,global,alloc,std \
    --crate-name "$(name "$3")" --output "$2/$(name "$3").$4" "${@:5}"
}

# source_step COMPILER FOLDER CRATE STEP
source_step() {
  local dependency children entry options=()
  children=$(dependencies "$3") || return 1
  entry=$(root "$3") || return 1
  for dependency in $children; do
    dependency=$2/$(name "$dependency")
    options+=(--interface "$dependency.interface" --codegen-interface "$dependency.codegen-interface")
  done
  [ "$4" != object ] || options+=(--baseline)
  step "$@" "${options[@]}" "$entry"
}

# Drain all siblings before propagating an error. A failed stage must stop writing.
wait_batch() {
  local pid status=0
  for pid; do wait "$pid" || status=$?; done
  return "$status"
}

# compile COMPILER FOLDER CRATE [STEP]. In bounded mode finish each crate
# before its dependents. Otherwise retain the original pipelining of objects.
compile() {
  local graph crate kind jobs=() interface status
  graph=$(crates "$3") || return 1
  for crate in $graph; do
    echo "  $(name "$crate")"
    if [[ -n $bootstrap_jobs ]]; then
      for kind in "${4:-object}" interface codegen-interface; do
        source_step "$1" "$2" "$crate" "$kind" &
        jobs+=($!)
        if ((${#jobs[@]} >= bootstrap_jobs)); then
          wait_batch "${jobs[@]}" || return $?
          jobs=()
        fi
      done
      wait_batch "${jobs[@]}" || return $?
      jobs=()
      continue
    fi
    source_step "$1" "$2" "$crate" "${4:-object}" &
    jobs+=($!)
    source_step "$1" "$2" "$crate" interface &
    interface=$!
    status=0
    source_step "$1" "$2" "$crate" codegen-interface || status=$?
    wait "$interface" || status=$?
    if ((status)); then
      wait_batch "${jobs[@]}" || true
      return "$status"
    fi
  done
  wait_batch "${jobs[@]}"
}

# compile_with_prover COMPILER FOLDER. It also writes the two files that the image needs.
compile_with_prover() {
  compile "$@" compiler/cli/rattle || return $?
  source_step "$@" compiler/antt shims || return $?
  step "$@" rattle imports "$2"/*.object
}

# optimize COMPILER FOLDER [-O3]. It compiles the whole compiler, by default as a dev build.
optimize() {
  local graph crate jobs=() limit
  limit=$(nproc)
  if [[ -n $bootstrap_jobs ]] && ((bootstrap_jobs < limit)); then limit=$bootstrap_jobs; fi
  compile "$1" "$2" compiler/cli/rattle bodies || return $?

  graph=$(crates compiler/cli/rattle) || return 1
  for crate in $graph; do
    if ((${#jobs[@]} >= limit)); then
      if ! wait "${jobs[0]}"; then
        wait_batch "${jobs[@]:1}" || true
        return 1
      fi
      jobs=("${jobs[@]:1}")
    fi
    optimize_crate "$1" "$2" "$crate" "${@:3}" &
    jobs+=($!)
  done
  wait_batch "${jobs[@]}"
}

# optimize_crate COMPILER FOLDER CRATE [-O3]. A crate may inline any function below it.
optimize_crate() {
  local graph below inputs=() own=$2/$(name "$3")
  graph=$(crates "$3") || return 1
  for below in $graph; do
    [[ $below != "$3" ]] || continue
    inputs+=("$2/$(name "$below").bodies")
  done
  step "$1" "$2" "$3" object "${@:4}" "$own.bodies" "${inputs[@]}" 2>&1 | sed '/no theorem covers it/d' >&2
}

# Cargo hashes a crate's path into its symbols, and that path is relative only inside the workspace.
# So this links antt into one. The lock file gives it the same versions of crates as antt has.
lay_out_image() {
  mkdir -p $workspace
  install -m 644 bootstrap/image/{Cargo.toml,*.rs} ../antt/Cargo.lock $workspace
  ln -sfn ../../../../antt $workspace/antt
  ln -sfn ../../../compiler/antt-facade $workspace/facade
}

# From stage 2 on they share one image. So that everyone's is the same, it gets none of the caller's
# variables. Cargo still reads its configuration files.
build_image() {
  # env -i drops Cargo's own job setting. Forward it as a single argument
  # unless prepare_jobs already combined it with the global ceiling.
  local image_jobs=("${cargo_jobs[@]}")
  if [[ -z $bootstrap_jobs && -v CARGO_BUILD_JOBS ]]; then
    image_jobs+=("--jobs=$CARGO_BUILD_JOBS")
  fi
  lay_out_image
  require_plain_files build/stage2/{antt.shims,rattle.imports}
  cp build/stage2/{antt.shims,rattle.imports} $workspace
  env -i -C ../antt PATH="$PATH" HOME="$HOME" ${CARGO_HOME:+"CARGO_HOME=$CARGO_HOME"} ${RUSTUP_HOME:+"RUSTUP_HOME=$RUSTUP_HOME"} \
    RUSTFLAGS="$RUSTFLAGS" RUSTC_WRAPPER="$RUSTC_WRAPPER" \
    cargo rustc "${image_jobs[@]}" --release --offline --target $musl --target-dir "$CARGO_TARGET_DIR" \
    --manifest-path "$PWD/$workspace/Cargo.toml" --bin image -- -Lnative=. -Clink-arg=--build-id=sha1
  require_same_crates $workspace/Cargo.lock
}

# link COMPILER FOLDER NAME OPTION..
link() {
  step "$1" "$2" "$3" link --unproved "${@:4}" "$2"/*.object
  require_plain_files "$2/$3.link"
  mv --no-target-directory "$2/$3.link" "$2/$3"
  chmod +x "$2/$3"
}
