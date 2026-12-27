# SPDX-License-Identifier: Apache-2.0
# Source from the Rattle checkout with a private scratch directory in work.
out=$(realpath -e bazel-bin)
[[ -f $out/bazel/logic.hashes ]]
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
[[ -s $work/libraries ]] || { echo "No logic libraries found." >&2; exit 1; }
